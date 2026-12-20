"""ALSA inspection and (confirmed) control through ``amixer`` / ``arecord``.

Nothing is assumed about which controls exist: every control is discovered
from ``amixer scontents`` / ``amixer controls`` at runtime.

Enumerated controls such as ``Capture Source`` are usually *not* simple
mixer controls on HDA codecs (the codec exposes them as an exclusive group
of capture switches), so they are read with ``amixer cget`` and written with
``amixer cset`` - never ``sset``.
"""

from __future__ import annotations

import re
from typing import Optional

from dataclasses import dataclass, field

from .models import AlsaCard, AlsaPcm, EnumControl, JackControl, MixerControl
from .runner import CommandResult, CommandRunner, default_runner
from .validation import (validate_card_index, validate_control_name,
                         validate_enum_item, validate_raw_level)

AMIXER_TIMEOUT = 4.0

# Enumerated controls that select a capture input on common codecs.
CAPTURE_SELECTOR_RE = re.compile(
    r"^(capture source|input source|capture input source|input select|"
    r"capture mux|digital input source|mic select)( \d+)?$", re.IGNORECASE)


# --------------------------------------------------------------------------
# Parsers (pure)
# --------------------------------------------------------------------------

_CARD_RE = re.compile(r"^\s*(\d+)\s+\[([^\]]+?)\s*\]:\s*(\S+)\s+-\s+(.*)$")


def parse_proc_cards(text: str) -> list:
    cards = []
    lines = text.splitlines()
    for i, line in enumerate(lines):
        m = _CARD_RE.match(line)
        if not m:
            continue
        long_name = lines[i + 1].strip() if i + 1 < len(lines) and not _CARD_RE.match(lines[i + 1]) else ""
        cards.append(AlsaCard(index=int(m.group(1)), id=m.group(2).strip(),
                              driver=m.group(3).strip(), name=m.group(4).strip(),
                              long_name=long_name))
    return cards


_PCM_RE = re.compile(
    r"^card (\d+): (\S+) \[(.*?)\], device (\d+): (.*?) \[(.*?)\]\s*$")


def parse_pcm_list(text: str, direction: str) -> list:
    """Parse ``arecord -l`` / ``aplay -l``."""
    pcms = []
    for line in text.splitlines():
        m = _PCM_RE.match(line.strip())
        if m:
            pcms.append(AlsaPcm(card=int(m.group(1)), card_id=m.group(2),
                                device=int(m.group(4)), name=m.group(5).strip(),
                                description=m.group(6).strip(), direction=direction))
    return pcms


_SIMPLE_RE = re.compile(r"^Simple mixer control '(.*)',(\d+)\s*$")
_CHANNEL_RE = re.compile(
    r"^\s+(Mono|Front Left|Front Right|Rear Left|Rear Right|Front Center|"
    r"Woofer|Side Left|Side Right|Rear Center):\s*(?:(Playback|Capture)\s*)?"
    r"(-?\d+)?\s*(?:\[(\d+)%\])?\s*(?:\[(-?[\d.]+)dB\])?\s*(?:\[(on|off)\])?\s*$")


def parse_scontents(text: str) -> list:
    """Parse ``amixer -c N scontents``."""
    controls = []
    ctl: Optional[MixerControl] = None
    for raw in text.splitlines():
        m = _SIMPLE_RE.match(raw)
        if m:
            ctl = MixerControl(name=m.group(1), index=int(m.group(2)))
            controls.append(ctl)
            continue
        if ctl is None:
            continue
        stripped = raw.strip()
        if stripped.startswith("Capabilities:"):
            ctl.capabilities = stripped.split(":", 1)[1].split()
        elif stripped.startswith("Limits:"):
            nums = re.findall(r"(-?\d+)\s*-\s*(-?\d+)", stripped)
            if nums:
                ctl.limits = (int(nums[0][0]), int(nums[0][1]))
        elif stripped.startswith("Items:"):
            ctl.items = re.findall(r"'([^']*)'", stripped)
        elif re.match(r"^Item\d+:", stripped):
            found = re.findall(r"'([^']*)'", stripped)
            if found:
                ctl.current_item = found[0]
        else:
            cm = _CHANNEL_RE.match(raw)
            if cm:
                chan = cm.group(1)
                if cm.group(3) is not None:
                    ctl.values[chan] = int(cm.group(3))
                if cm.group(4) is not None:
                    ctl.percents[chan] = int(cm.group(4))
                if cm.group(5) is not None:
                    ctl.db[chan] = float(cm.group(5))
                if cm.group(6) is not None:
                    ctl.switches[chan] = cm.group(6) == "on"
    return controls


_CTL_LINE_RE = re.compile(r"^numid=(\d+),iface=(\w+),name='(.*?)'(?:,index=(\d+))?(?:,device=(\d+))?")


def parse_controls(text: str) -> list:
    """Parse ``amixer -c N controls`` -> list of (numid, iface, name, index)."""
    out = []
    for line in text.splitlines():
        m = _CTL_LINE_RE.match(line.strip())
        if m:
            out.append((int(m.group(1)), m.group(2), m.group(3), int(m.group(4) or 0)))
    return out


def parse_cget(text: str) -> dict:
    """Parse ``amixer cget`` output for ENUMERATED / BOOLEAN / INTEGER."""
    info = {"numid": -1, "name": "", "type": "", "access": "", "items": [],
            "values": []}
    for raw in text.splitlines():
        line = raw.strip()
        m = _CTL_LINE_RE.match(line)
        if m:
            info["numid"] = int(m.group(1))
            info["name"] = m.group(3)
            continue
        if line.startswith("; type="):
            for part in line[2:].split(","):
                k, _, v = part.partition("=")
                if k == "type":
                    info["type"] = v
                elif k == "access":
                    info["access"] = v
        elif line.startswith("; Item #"):
            im = re.match(r"; Item #(\d+) '(.*)'", line)
            if im:
                info["items"].append(im.group(2))
        elif line.startswith(": values="):
            info["values"] = line.split("=", 1)[1].split(",")
    return info


def parse_contents(text: str) -> list:
    """Split ``amixer -c N contents`` into per-control cget dicts (one call
    returns every control with its type and value)."""
    blocks, cur = [], []
    for line in text.splitlines():
        if line.startswith("numid=") and cur:
            blocks.append("\n".join(cur))
            cur = []
        cur.append(line)
    if cur:
        blocks.append("\n".join(cur))
    return [b for b in blocks if b.startswith("numid=")]


def enum_from_cget(text: str) -> Optional[EnumControl]:
    info = parse_cget(text)
    if info["type"] != "ENUMERATED":
        return None
    current = -1
    if info["values"]:
        try:
            current = int(info["values"][0])
        except ValueError:
            current = -1
    return EnumControl(name=info["name"], numid=info["numid"], items=info["items"],
                       current_index=current, writable="w" in info["access"])


def jack_from_cget(text: str) -> Optional[JackControl]:
    info = parse_cget(text)
    if info["type"] != "BOOLEAN" or not info["name"]:
        return None
    vals = info["values"]
    plugged = None if not vals else vals[0].strip() == "on"
    return JackControl(name=info["name"], plugged=plugged,
                       phantom="Phantom" in info["name"])


@dataclass
class AlsaState:
    """Everything the UI needs about one card, from two amixer calls."""
    card: int
    controls: list = field(default_factory=list)     # MixerControl
    selectors: list = field(default_factory=list)    # EnumControl
    jacks: list = field(default_factory=list)        # JackControl
    error: str = ""

    @property
    def capture_controls(self) -> list:
        return [c for c in self.controls if c.is_capture]

    def control(self, name: str):
        for c in self.controls:
            if c.name == name:
                return c
        return None


def state_from_outputs(card: int, scontents: str, contents: str) -> AlsaState:
    st = AlsaState(card=card, controls=parse_scontents(scontents))
    for block in parse_contents(contents):
        m = _CTL_LINE_RE.match(block.splitlines()[0])
        if not m:
            continue
        iface, name = m.group(2), m.group(3)
        if iface == "MIXER" and CAPTURE_SELECTOR_RE.match(name):
            enum = enum_from_cget(block)
            if enum:
                st.selectors.append(enum)
        elif iface == "CARD" and name.endswith("Jack"):
            jack = jack_from_cget(block)
            if jack:
                st.jacks.append(jack)
    return st


# --------------------------------------------------------------------------
# Backend
# --------------------------------------------------------------------------

class AlsaBackend:
    def __init__(self, runner: CommandRunner = default_runner,
                 proc_cards_path: str = "/proc/asound/cards"):
        self.runner = runner
        self.proc_cards_path = proc_cards_path

    @property
    def amixer_available(self) -> bool:
        return self.runner.available("amixer")

    def cards(self) -> list:
        try:
            with open(self.proc_cards_path, encoding="utf-8", errors="replace") as fh:
                return parse_proc_cards(fh.read())
        except OSError:
            return []

    def capture_pcms(self) -> list:
        res = self.runner.run(["arecord", "-l"], timeout=AMIXER_TIMEOUT)
        return parse_pcm_list(res.stdout, "capture") if res.ok else []

    def playback_pcms(self) -> list:
        res = self.runner.run(["aplay", "-l"], timeout=AMIXER_TIMEOUT)
        return parse_pcm_list(res.stdout, "playback") if res.ok else []

    def _amixer(self, card: int, *args, mutating=False) -> CommandResult:
        card = validate_card_index(card)
        return self.runner.run(["amixer", "-c", str(card), *args],
                               timeout=AMIXER_TIMEOUT, mutating=mutating)

    def simple_controls(self, card: int) -> list:
        res = self._amixer(card, "scontents")
        return parse_scontents(res.stdout) if res.ok else []

    def raw_controls(self, card: int) -> list:
        res = self._amixer(card, "controls")
        return parse_controls(res.stdout) if res.ok else []

    def state(self, card: int) -> AlsaState:
        sres = self._amixer(card, "scontents")
        if not sres.ok:
            return AlsaState(card=card, error=sres.summary())
        cres = self._amixer(card, "contents")
        return state_from_outputs(card, sres.stdout, cres.stdout if cres.ok else "")

    def capture_controls(self, card: int) -> list:
        """Simple controls relevant to recording (mic, boost, capture)."""
        return [c for c in self.simple_controls(card) if c.is_capture]

    def enum_selectors(self, card: int) -> list:
        """Discover enumerated capture-selector controls (e.g. Capture Source)."""
        found = []
        seen = set()
        for numid, iface, name, _idx in self.raw_controls(card):
            if iface != "MIXER" or not CAPTURE_SELECTOR_RE.match(name) or numid in seen:
                continue
            seen.add(numid)
            res = self._amixer(card, "cget", f"numid={numid}")
            if res.ok:
                ctl = enum_from_cget(res.stdout)
                if ctl:
                    found.append(ctl)
        return found

    def jacks(self, card: int) -> list:
        out = []
        for numid, iface, name, _idx in self.raw_controls(card):
            if iface == "CARD" and name.endswith("Jack"):
                res = self._amixer(card, "cget", f"numid={numid}")
                if res.ok:
                    jack = jack_from_cget(res.stdout)
                    if jack:
                        out.append(jack)
        return out

    # ---- state-changing operations (callers must confirm with the user) ----

    def set_enum(self, card: int, control: str, item: str,
                 known: Optional[EnumControl] = None) -> CommandResult:
        """``amixer -c N cset name='Capture Source' <index>``.

        The item is resolved to its index from the live control, so an item
        that does not exist on this hardware is rejected.
        """
        validate_control_name(control)
        validate_enum_item(item)
        ctl = known
        if ctl is None:
            res = self._amixer(card, "cget", f"name={control}")
            if not res.ok:
                return res
            ctl = enum_from_cget(res.stdout)
        if ctl is None or item not in ctl.items:
            return CommandResult(["amixer"], -1,
                                 error=f"'{item}' is not an option of '{control}' on this card")
        if not ctl.writable:
            return CommandResult(["amixer"], -1, error=f"'{control}' is read-only")
        return self._amixer(card, "cset", f"name={control}", str(ctl.items.index(item)),
                            mutating=True)

    def set_level(self, card: int, control: MixerControl, raw: int) -> CommandResult:
        validate_control_name(control.name)
        if control.limits is None:
            return CommandResult(["amixer"], -1, error=f"'{control.name}' has no level")
        value = validate_raw_level(raw, *control.limits)
        return self._amixer(card, "sset", f"{control.name},{control.index}", str(value),
                            mutating=True)

    def set_capture_switch(self, card: int, control: MixerControl, on: bool) -> CommandResult:
        validate_control_name(control.name)
        if not control.has_capture_switch:
            return CommandResult(["amixer"], -1,
                                 error=f"'{control.name}' has no capture switch")
        return self._amixer(card, "sset", f"{control.name},{control.index}",
                            "cap" if on else "nocap", mutating=True)

    @staticmethod
    def describe_enum(card: int, control: str, item: str, index: int) -> str:
        return f"amixer -c {card} cset name='{control}' {index}    # {item}"

    @staticmethod
    def describe_level(card: int, control: MixerControl, raw: int) -> str:
        return f"amixer -c {card} sset '{control.name}',{control.index} {raw}"

    @staticmethod
    def describe_switch(card: int, control: MixerControl, on: bool) -> str:
        return f"amixer -c {card} sset '{control.name}',{control.index} {'cap' if on else 'nocap'}"

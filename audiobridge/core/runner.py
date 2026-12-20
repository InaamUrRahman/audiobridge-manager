"""Safe subprocess execution.

Rules enforced here:
* Only programs from an explicit allow-list can be run.
* Arguments are passed as a list - never through a shell.
* Every call has a timeout.
* Missing programs and timeouts become a CommandResult, never an exception.
* Every call is logged (``audiobridge.commands`` logger).
* Commands that change state are tagged ``mutating=True`` so they are
  recorded in the change history.
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

log = logging.getLogger("audiobridge.commands")

ALLOWED_PROGRAMS = frozenset({
    "pactl", "pw-cli", "pw-dump", "wpctl", "pw-record", "pw-play", "pw-cat",
    "arecord", "aplay", "amixer", "parec", "paplay", "notify-send",
    "systemctl", "flatpak", "lspci", "lsusb", "id", "getfacl", "ls",
})

DEFAULT_TIMEOUT = 5.0


@dataclass
class CommandResult:
    args: list
    returncode: int
    stdout: str = ""
    stderr: str = ""
    duration: float = 0.0
    missing: bool = False        # program not installed
    timed_out: bool = False
    error: str = ""              # local error (validation, OS error)
    started: float = field(default_factory=time.time)

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not (self.missing or self.timed_out or self.error)

    @property
    def command_line(self) -> str:
        return " ".join(_quote(a) for a in self.args)

    def summary(self) -> str:
        if self.missing:
            return f"'{self.args[0]}' is not installed"
        if self.timed_out:
            return f"'{self.command_line}' timed out"
        if self.error:
            return self.error
        if self.returncode != 0:
            return (self.stderr or self.stdout).strip() or f"exit code {self.returncode}"
        return "OK"


def _quote(arg: str) -> str:
    if arg and all(c.isalnum() or c in "-_./:=,@+%" for c in arg):
        return arg
    return "'" + arg.replace("'", "'\\''") + "'"


class CommandRunner:
    """Runs allow-listed programs. Injectable ``executor`` for tests."""

    def __init__(self, executor: Optional[Callable[..., CommandResult]] = None):
        self._executor = executor
        self._which_cache: dict = {}
        self.history: list = []          # mutating commands only
        self.history_listeners: list = []

    def which(self, program: str) -> Optional[str]:
        if program not in self._which_cache:
            self._which_cache[program] = shutil.which(program)
        return self._which_cache[program]

    def available(self, program: str) -> bool:
        if self._executor is not None:
            return True
        return self.which(program) is not None

    def run(self, args: Sequence[str], timeout: float = DEFAULT_TIMEOUT,
            mutating: bool = False, env_extra: Optional[dict] = None) -> CommandResult:
        args = [str(a) for a in args]
        if not args:
            return CommandResult(args, -1, error="Empty command")
        program = args[0]
        if program not in ALLOWED_PROGRAMS:
            log.error("Refused to run non-allow-listed program: %s", program)
            return CommandResult(args, -1, error=f"Program '{program}' is not allowed")

        if self._executor is not None:
            result = self._executor(args, timeout=timeout)
        else:
            result = self._execute(args, timeout, env_extra)

        level = logging.INFO if mutating else logging.DEBUG
        if not result.ok:
            level = logging.WARNING
        log.log(level, "%s -> %s (%.2fs)", result.command_line,
                "ok" if result.ok else result.summary()[:200], result.duration)
        if mutating:
            self.history.append(result)
            for cb in list(self.history_listeners):
                try:
                    cb(result)
                except Exception:  # listener errors must not break commands
                    log.exception("history listener failed")
        return result

    def _execute(self, args, timeout, env_extra) -> CommandResult:
        path = self.which(args[0])
        if path is None:
            return CommandResult(args, 127, missing=True)
        env = dict(os.environ)
        env["LC_ALL"] = "C"            # stable, parseable English output
        env.pop("LANGUAGE", None)
        if env_extra:
            env.update(env_extra)
        start = time.monotonic()
        try:
            proc = subprocess.run(
                [path] + args[1:], stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                timeout=timeout, env=env, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            return CommandResult(args, -1, _decode(exc.stdout), _decode(exc.stderr),
                                 time.monotonic() - start, timed_out=True)
        except OSError as exc:
            return CommandResult(args, -1, error=f"Could not run {args[0]}: {exc}",
                                 duration=time.monotonic() - start)
        return CommandResult(args, proc.returncode, _decode(proc.stdout),
                             _decode(proc.stderr), time.monotonic() - start)


def _decode(data) -> str:
    if data is None:
        return ""
    if isinstance(data, str):
        return data
    return data.decode("utf-8", errors="replace")


# Shared default runner for the application.
default_runner = CommandRunner()

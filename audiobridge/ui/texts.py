"""Long English texts (also used as translation keys in urdu.py)."""

AMP_WARNING = (
    "This input uses the 3.5 mm jack. Your amplifier is connected through a 3.5 mm AUX cable. "
    "A microphone input expects only a few millivolts: connecting an amplifier's SPEAKER OUT can "
    "destroy the input, and even LINE OUT / REC OUT is about 100x too hot for a mic input "
    "(heavy distortion) unless you use a proper attenuator or a USB line-in interface. "
    "Selecting this port also tells the codec to listen on the combo jack.")

AMP_OUT_WARNING = (
    "The 3.5 mm headphone/line-out jack may feed your amplifier. Before switching or raising the "
    "level: turn the amplifier volume DOWN, keep the computer output at or below about 70 %, then "
    "raise the amplifier slowly. Plug into the amplifier's AUX / LINE IN only.")

OBS_HOWTO_HTML = (
            "<p>OBS does not allow other programs to draw inside its Audio Mixer. The only reliable "
            "way is an <b>OBS Python script running inside OBS</b>. It renames the audio source, and "
            "the Mixer shows source names. So the tag appears in the Mixer <i>and</i> in the "
            "Sources list (OBS uses one name for both).</p>"
            "<ol><li>Click <b>Install / update OBS script</b> (copies the script into OBS's own "
            "scripts folder).</li>"
            "<li>In OBS: <b>Tools → Scripts → +</b> and choose <code>audiobridge_obs_status.py</code>.</li>"
            "<li>Python scripting already works in your OBS Flatpak (it ships its own Python).</li>"
            "<li>Tick the sources to tag (or leave 'all audio input sources'), and enable "
            "'Show [NO SIGNAL]' if wanted.</li>"
            "<li>Removing the script (or closing OBS) restores the original names.</li></ol>"
            "<p><b>Device presence</b> ([CONNECTED]/[REMOVED]) is checked by the script itself with "
            "<code>pactl</code>, which works inside the Flatpak sandbox through the PulseAudio socket "
            "(with a <code>flatpak-spawn --host</code> fallback). This works even when AudioBridge "
            "Manager is closed.</p>"
            "<p><b>Signal</b> ([NO SIGNAL]) cannot be measured from an OBS Python script (OBS does not "
            "give Python scripts its level meter callbacks). The script reads the level from "
            "AudioBridge Manager's status file instead "
            "(<code>~/.local/state/audiobridge-manager/status.json</code>). [NO SIGNAL] therefore "
            "only appears while AudioBridge Manager is running; otherwise the script falls back to "
            "[CONNECTED]/[REMOVED] only.</p>"
            "<p><b>Limitation:</b> while a source name carries a tag, scene collections save that name. "
            "The script strips its own tags on load and unload, so names return to normal "
            "automatically.</p>")

SAFETY_HTML = """
<h3>Your setup</h3>
<p>Your amplifier is connected with a 3.5 mm AUX cable, and the laptop has <b>one combined
headphone/microphone jack</b> (4-pole TRRS, CTIA standard). One socket handles both output and
microphone input, so it matters a lot what is plugged in and which mode is selected.</p>

<h3>Signal levels - why they matter</h3>
<table border="0" cellpadding="4">
<tr><td><b>Microphone level</b></td><td>about 0.001-0.01 V (millivolts). This is what the combo jack's mic input expects.</td></tr>
<tr><td><b>LINE OUT</b></td><td>about 0.3-2 V. A fixed or volume-controlled output for feeding other equipment.
About 100x stronger than a mic signal. It distorts badly on a mic input, and the input's "plug-in power" (bias voltage) is pushed into the source.</td></tr>
<tr><td><b>REC OUT / TAPE OUT</b></td><td>line level (about 0.3-1 V) at a <i>fixed</i> level, meant for recorders.
This is the <b>right output to use for recording an amplifier</b>, but it needs a LINE IN, a USB audio interface, or an attenuator. It must not go straight into a mic input.</td></tr>
<tr><td><b>SPEAKER OUT</b></td><td>amplified power: from several volts up to tens of volts, with current to drive speakers.
<span style="color:#ef5350"><b>Never connect it to any computer input.</b></span> It can destroy the sound card, and with bridged amplifiers it can damage the amplifier too.</td></tr>
<tr><td><b>Headphone out</b></td><td>a small power amplifier. Treat it like line level or higher. Use the amplifier's headphone jack only with an attenuator.</td></tr>
</table>

<h3>Safe ways to connect</h3>
<ul>
<li><b>Computer → amplifier (playback):</b> laptop headphone jack → amplifier AUX/LINE IN. Turn the amplifier volume
<b>down</b> first, set the laptop to about 50-70 %, then raise the amplifier slowly. Use a 3-pole (TRS) stereo cable;
a 4-pole cable can short the mic contact.</li>
<li><b>Amplifier → computer (recording):</b> use the amplifier's REC OUT / TAPE OUT / PRE OUT, connected to a
<b>USB audio interface or USB sound card with a LINE IN</b>. A passive attenuator (-30 to -40 dB) into the
combo-jack mic input is a fallback only. Expect lower quality and mono audio.</li>
<li>Never use mic <b>boost</b> with a line-level signal.</li>
<li>Make connections with all volumes at minimum and the amplifier preferably off.</li>
</ul>

<h3>What this app will and will not do</h3>
<ul>
<li>It starts with <b>read-only</b> diagnostics. Nothing is changed when it opens.</li>
<li>Every change to routing or hardware (default device, port, ALSA capture source, boost, capture switch) asks
for confirmation first and shows the exact command. Selecting a jack-based input also needs an explicit
acknowledgement.</li>
<li>It never runs <code>sudo</code>, never edits system configuration files, and never sets volumes above 100 %.</li>
<li>It cannot detect electrically what is plugged into the jack. Jack sensing only reports <i>that</i> a plug is
present, not whether it carries a microphone or a speaker signal.</li>
</ul>
"""

# -*- coding: utf-8 -*-
"""Urdu translations. Keys are the exact English UI strings.

Technical names (ALSA, PipeWire, OBS, dBFS, LINE OUT, ...) are kept in Latin
script because that is how they appear on hardware and in commands.
"""

from .texts import AMP_OUT_WARNING, AMP_WARNING, OBS_HOWTO_HTML, SAFETY_HTML

UR = {
    # --- navigation / window ------------------------------------------------
    "Dashboard": "ڈیش بورڈ",
    "Audio Devices": "آڈیو آلات",
    "Input Manager": "ان پٹ مینیجر",
    "Output Manager": "آؤٹ پٹ مینیجر",
    "Connection Monitor": "کنکشن مانیٹر",
    "Diagnostics": "تشخیص",
    "OBS Integration": "OBS انضمام",
    "Audio Safety": "آڈیو حفاظت",
    "Settings": "ترتیبات",
    "Audio device manager · v{v}": "آڈیو آلات مینیجر · v{v}",
    "Last refresh {t} · {s} · read-only until you confirm a change":
        "آخری تازہ کاری {t} · {s} · جب تک آپ تبدیلی کی تصدیق نہ کریں، صرف پڑھنے کا موڈ",
    "Last refresh {t} · ERROR: {e}": "آخری تازہ کاری {t} · خرابی: {e}",
    "Sound server running": "ساؤنڈ سرور چل رہا ہے",
    "Sound server not reachable": "ساؤنڈ سرور تک رسائی نہیں",

    # --- status labels --------------------------------------------------------
    "CONNECTED": "منسلک",
    "DISCONNECTED": "منقطع",
    "NO SIGNAL": "سگنل نہیں",
    "ACTIVE": "فعال",
    "UNKNOWN": "نامعلوم",
    "RECONNECTED": "دوبارہ منسلک",
    "NEW": "نیا",
    "UNPLUGGED": "پلگ نکالا گیا",
    "PLUGGED": "پلگ لگایا گیا",
    "Running": "چل رہا ہے",
    "Idle": "غیر مصروف",
    "Suspended": "معطل",
    "Unknown": "نامعلوم",

    # --- device types ---------------------------------------------------------
    "Monitor (loopback of output)": "مانیٹر (آؤٹ پٹ کی لوپ بیک)",
    "Bluetooth": "بلوٹوتھ",
    "HDMI / DisplayPort": "HDMI / DisplayPort",
    "USB audio": "USB آڈیو",
    "Internal Mic": "اندرونی مائیک",
    "Headset Mic": "ہیڈسیٹ مائیک",
    "Headphone/Combo-jack Mic": "ہیڈفون/کومبو جیک مائیک",
    "Line In": "لائن اِن",
    "Microphone / Capture": "مائیکروفون / ریکارڈنگ",
    "Speakers": "اسپیکرز",
    "Headphones / Line Out jack": "ہیڈفون / لائن آؤٹ جیک",
    "Line Out": "لائن آؤٹ",
    "Playback device": "پلے بیک آلہ",

    # --- dashboard ------------------------------------------------------------
    "Live overview of your audio devices. Status refreshes automatically.":
        "آپ کے آڈیو آلات کا براہِ راست جائزہ۔ حالت خودکار طور پر تازہ ہوتی ہے۔",
    "Sound server": "ساؤنڈ سرور",
    "Default output": "طے شدہ آؤٹ پٹ",
    "Default input": "طے شدہ ان پٹ",
    "Input signal (default input)": "ان پٹ سگنل (طے شدہ ان پٹ)",
    "Devices": "آلات",
    "ALSA capture source": "ALSA ریکارڈنگ ذریعہ",
    "Alerts": "انتباہات",
    "Recent connection events": "حالیہ کنکشن واقعات",
    "{p} playback · {r} recording": "{p} پلے بیک · {r} ریکارڈنگ",
    "{m} monitor source(s) · {d} disconnected": "{m} مانیٹر ذرائع · {d} منقطع",
    "No microphone or input device is visible to PipeWire.":
        "PipeWire کو کوئی مائیکروفون یا ان پٹ آلہ نظر نہیں آ رہا۔",
    "The default input '{d}' is muted - applications record silence.":
        "طے شدہ ان پٹ '{d}' خاموش (mute) ہے - ایپلیکیشنز صرف خاموشی ریکارڈ کریں گی۔",
    "The default input's jack reports nothing plugged in.":
        "طے شدہ ان پٹ کا جیک بتا رہا ہے کہ اس میں کچھ نہیں لگا۔",
    "<b>Amplifier safety:</b> your amplifier is connected through the 3.5 mm jack. Never connect a "
    "SPEAKER OUT to the computer. Read the Audio Safety guide before changing inputs.":
        "<b>ایمپلیفائر کی حفاظت:</b> آپ کا ایمپلیفائر 3.5 ملی میٹر جیک سے جڑا ہے۔ کمپیوٹر سے کبھی "
        "SPEAKER OUT نہ جوڑیں۔ ان پٹ تبدیل کرنے سے پہلے آڈیو حفاظت کی گائیڈ پڑھیں۔",
    "Open safety guide": "حفاظتی گائیڈ کھولیں",
    "Not reachable": "رسائی نہیں",
    "None": "کوئی نہیں",
    "'{n}' on card {c} · options: {o}": "کارڈ {c} پر '{n}' · اختیارات: {o}",
    "No selector": "کوئی سلیکٹر نہیں",
    "This hardware has no enumerated capture-source control.":
        "اس ہارڈویئر میں ریکارڈنگ ذریعہ منتخب کرنے کا کوئی کنٹرول نہیں۔",
    "No connection changes since the app started.": "ایپ شروع ہونے کے بعد سے کنکشن میں کوئی تبدیلی نہیں ہوئی۔",
    "Sound server problem: {e}": "ساؤنڈ سرور کا مسئلہ: {e}",
    "ALSA 'Capture' switch is OFF on card {c} - recording is disabled in hardware.":
        "کارڈ {c} پر ALSA 'Capture' سوئچ بند ہے - ہارڈویئر میں ریکارڈنگ بند ہے۔",
    "Capture gain is at maximum with mic boost enabled on card {c}. This often causes "
    "clipping/distortion - consider lowering Capture volume or boost.":
        "کارڈ {c} پر ریکارڈنگ گین زیادہ سے زیادہ ہے اور مائیک بوسٹ بھی آن ہے۔ اس سے اکثر آواز پھٹتی "
        "(clipping) ہے - Capture والیوم یا بوسٹ کم کرنے پر غور کریں۔",
    "Input device disconnected: {d}": "ان پٹ آلہ منقطع ہو گیا: {d}",
    "No problems detected.": "کوئی مسئلہ نہیں ملا۔",
    "Peak {db} dBFS": "چوٹی {db} dBFS",
    "Silence": "خاموشی",
    "Volume {v}%": "والیوم {v}%",
    "MUTED": "خاموش",

    # --- devices page -----------------------------------------------------------
    "All playback and recording devices known to PipeWire. Green rows are active, red rows are "
    "unplugged or removed. Refreshes every few seconds.":
        "PipeWire کو معلوم تمام پلے بیک اور ریکارڈنگ آلات۔ سبز قطاریں فعال ہیں، سرخ قطاریں نکالے گئے "
        "یا ہٹائے گئے آلات ہیں۔ ہر چند سیکنڈ بعد تازہ ہوتا ہے۔",
    "Playback devices": "پلے بیک آلات",
    "Set as default output": "طے شدہ آؤٹ پٹ بنائیں",
    "Recording devices": "ریکارڈنگ آلات",
    "Show monitor sources (loopback of outputs)": "مانیٹر ذرائع دکھائیں (آؤٹ پٹ کی لوپ بیک)",
    "Set as default input": "طے شدہ ان پٹ بنائیں",
    "output": "آؤٹ پٹ",
    "input": "ان پٹ",
    "If this output feeds your amplifier, turn the amplifier volume DOWN first. Switching outputs "
    "can change the level that reaches it.":
        "اگر یہ آؤٹ پٹ آپ کے ایمپلیفائر کو جاتا ہے تو پہلے ایمپلیفائر کا والیوم کم کریں۔ آؤٹ پٹ بدلنے "
        "سے اس تک پہنچنے والی آواز کی سطح بدل سکتی ہے۔",
    "Status meanings: ACTIVE = audio signal detected, CONNECTED = present but signal not measured, "
    "NO SIGNAL = present but silent, DISCONNECTED = removed or unplugged.":
        "حالت کے معنی: فعال = آڈیو سگنل موجود، منسلک = آلہ موجود مگر سگنل نہیں ناپا گیا، "
        "سگنل نہیں = آلہ موجود مگر خاموش، منقطع = ہٹایا گیا یا پلگ نکالا گیا۔",
    "Change default {w}": "طے شدہ {w} تبدیل کریں",
    "Make '{d}' the default {w} for all applications?": "کیا '{d}' کو تمام ایپلیکیشنز کے لیے طے شدہ {w} بنایا جائے؟",
    "Removed": "ہٹا دیا گیا",
    "Muted": "خاموش",
    "Default": "طے شدہ",
    "Status": "حالت",
    "Name": "نام",
    "Type": "قسم",
    "State": "کیفیت",
    "Volume": "والیوم",
    "Device ID": "آلے کی شناخت",

    # --- diagnostics -----------------------------------------------------------
    "Audio Diagnostics": "آڈیو تشخیص",
    "Read-only checks of your audio system. Results can be copied and are saved to the diagnostics "
    "history.":
        "آپ کے آڈیو سسٹم کی صرف پڑھنے والی جانچ۔ نتائج کاپی کیے جا سکتے ہیں اور تشخیصی تاریخ میں محفوظ ہوتے ہیں۔",
    "Checks": "جانچیں",
    "Run all checks": "تمام جانچیں چلائیں",
    "Diagnostic output (copyable)": "تشخیصی نتیجہ (کاپی کے قابل)",
    "Run a check to see results here.": "نتائج یہاں دیکھنے کے لیے کوئی جانچ چلائیں۔",
    "Copy all": "سب کاپی کریں",
    "Clear": "صاف کریں",
    "Save report…": "رپورٹ محفوظ کریں…",
    "Open history and logs folder": "تاریخ اور لاگ فولڈر کھولیں",
    "Running {n} check(s)…": "{n} جانچیں چل رہی ہیں…",
    "Save diagnostic report": "تشخیصی رپورٹ محفوظ کریں",
    "All checks only read information. 'Test audio recording' records 3 seconds from the default "
    "input into the app's own folder - it changes no settings.":
        "تمام جانچیں صرف معلومات پڑھتی ہیں۔ 'آڈیو ریکارڈنگ ٹیسٹ' طے شدہ ان پٹ سے 3 سیکنڈ ایپ کے اپنے "
        "فولڈر میں ریکارڈ کرتا ہے - کوئی ترتیب نہیں بدلتی۔",
    "All checks passed.": "تمام جانچیں کامیاب رہیں۔",
    "Finished with warnings - see [WARN] lines.": "انتباہات کے ساتھ مکمل - [WARN] والی سطریں دیکھیں۔",
    "Problems found - see [FAIL] lines.": "مسائل ملے - [FAIL] والی سطریں دیکھیں۔",
    "Detect audio hardware": "آڈیو ہارڈویئر تلاش کریں",
    "Inspect ALSA cards": "ALSA کارڈز کا معائنہ",
    "Inspect capture devices": "ریکارڈنگ آلات کا معائنہ",
    "Inspect PipeWire sources/sinks": "PipeWire ذرائع/سنکس کا معائنہ",
    "Inspect pactl sources": "pactl ذرائع کا معائنہ",
    "Check PipeWire/WirePlumber services": "PipeWire/WirePlumber سروسز کی جانچ",
    "Check microphone permissions": "مائیکروفون اجازتوں کی جانچ",
    "Test audio recording": "آڈیو ریکارڈنگ ٹیسٹ",

    # --- input page -------------------------------------------------------------
    "Microphones and line inputs: choose the capture source, set levels, watch the live signal and "
    "make a test recording.":
        "مائیکروفون اور لائن ان پٹ: ریکارڈنگ ذریعہ منتخب کریں، سطح طے کریں، براہِ راست سگنل دیکھیں اور "
        "ٹیسٹ ریکارڈنگ کریں۔",
    "Input device": "ان پٹ آلہ",
    "Capture source (PipeWire port - recommended)": "ریکارڈنگ ذریعہ (PipeWire پورٹ - تجویز کردہ)",
    "Apply capture source": "ریکارڈنگ ذریعہ لاگو کریں",
    "Capture level and live signal": "ریکارڈنگ سطح اور براہِ راست سگنل",
    "Microphone capture enabled (unmuted)": "مائیکروفون ریکارڈنگ فعال (آواز کھلی)",
    "Hardware controls (ALSA - advanced)": "ہارڈویئر کنٹرولز (ALSA - ایڈوانسڈ)",
    "Test recording": "ٹیسٹ ریکارڈنگ",
    "Record test": "ٹیسٹ ریکارڈ کریں",
    "Stop": "روکیں",
    "Play recording": "ریکارڈنگ چلائیں",
    "Open recordings folder": "ریکارڈنگ فولڈر کھولیں",
    "Type: {ty} · State: {st} · Device ID: {id}": "قسم: {ty} · کیفیت: {st} · آلے کی شناخت: {id}",
    AMP_WARNING:
        "یہ ان پٹ 3.5 ملی میٹر جیک استعمال کرتا ہے۔ آپ کا ایمپلیفائر 3.5 ملی میٹر AUX کیبل سے جڑا ہے۔ "
        "مائیکروفون ان پٹ صرف چند ملی وولٹ کی توقع کرتا ہے: ایمپلیفائر کا SPEAKER OUT جوڑنے سے ان پٹ "
        "خراب ہو سکتا ہے، اور LINE OUT / REC OUT بھی مائیک ان پٹ کے لیے تقریباً 100 گنا زیادہ طاقتور ہے "
        "(شدید بگاڑ)، جب تک آپ مناسب attenuator یا USB لائن اِن انٹرفیس استعمال نہ کریں۔ یہ پورٹ منتخب "
        "کرنے سے کوڈیک کومبو جیک پر سننا شروع کر دیتا ہے۔",
    "I confirm only a microphone, or a properly attenuated line-level signal, is connected - NOT an "
    "amplifier speaker output.":
        "میں تصدیق کرتا/کرتی ہوں کہ صرف مائیکروفون، یا مناسب طریقے سے کم کیا گیا لائن لیول سگنل جڑا ہے - "
        "ایمپلیفائر کا اسپیکر آؤٹ پٹ نہیں۔",
    "Raising mic boost increases sensitivity a lot (+10 dB or more per step). Never use boost with "
    "line-level or amplifier signals.":
        "مائیک بوسٹ بڑھانے سے حساسیت بہت بڑھ جاتی ہے (ہر قدم پر +10 dB یا زیادہ)۔ لائن لیول یا "
        "ایمپلیفائر سگنل کے ساتھ کبھی بوسٹ استعمال نہ کریں۔",
    "Recording {s} seconds from '{d}'… speak now.": "'{d}' سے {s} سیکنڈ ریکارڈنگ ہو رہی ہے… اب بولیں۔",
    "Choose which physical input this device listens to. WirePlumber then sets the matching ALSA "
    "'Capture Source' for you.":
        "منتخب کریں کہ یہ آلہ کس جسمانی ان پٹ کو سنے۔ پھر WirePlumber آپ کے لیے مطابقت رکھنے والا "
        "ALSA 'Capture Source' خود طے کر دیتا ہے۔",
    "These change the sound card directly. Every change asks for confirmation and shows the exact "
    "command. WirePlumber may re-apply its own settings when the port changes.":
        "یہ براہِ راست ساؤنڈ کارڈ کو بدلتے ہیں۔ ہر تبدیلی سے پہلے تصدیق مانگی جاتی ہے اور اصل کمانڈ "
        "دکھائی جاتی ہے۔ پورٹ بدلنے پر WirePlumber اپنی ترتیبات دوبارہ لاگو کر سکتا ہے۔",
    "No test recording yet.": "ابھی تک کوئی ٹیسٹ ریکارڈنگ نہیں۔",
    "Playback goes to the default output. Keep the amplifier volume low.":
        "پلے بیک طے شدہ آؤٹ پٹ پر جاتا ہے۔ ایمپلیفائر کا والیوم کم رکھیں۔",
    "No input device found.": "کوئی ان پٹ آلہ نہیں ملا۔",
    "Active: {p}": "فعال: {p}",
    "This device has no selectable ports.": "اس آلے میں منتخب کرنے کے لیے کوئی پورٹ نہیں۔",
    "Change default input": "طے شدہ ان پٹ تبدیل کریں",
    "Make '{d}' the default input for all applications?": "کیا '{d}' کو تمام ایپلیکیشنز کے لیے طے شدہ ان پٹ بنایا جائے؟",
    "Change capture source": "ریکارڈنگ ذریعہ تبدیل کریں",
    "Switch '{d}' to listen on '{p}'?": "کیا '{d}' کو '{p}' پر سننے کے لیے بدلا جائے؟",
    "Sound card {c}": "ساؤنڈ کارڈ {c}",
    "Apply": "لاگو کریں",
    "Change ALSA capture source": "ALSA ریکارڈنگ ذریعہ تبدیل کریں",
    "Set '{n}' on card {c} from '{a}' to '{b}'. PipeWire's port selection above is normally "
    "preferred.":
        "کارڈ {c} پر '{n}' کو '{a}' سے '{b}' پر طے کریں۔ عام طور پر اوپر PipeWire کا پورٹ انتخاب بہتر ہے۔",
    "Change hardware level": "ہارڈویئر سطح تبدیل کریں",
    "Set '{n}' on card {c} to {v} (currently {o}).": "کارڈ {c} پر '{n}' کو {v} پر طے کریں (موجودہ {o})۔",
    "Change hardware capture switch": "ہارڈویئر ریکارڈنگ سوئچ تبدیل کریں",
    "Turn '{n}' capture {s} on card {c}?": "کیا کارڈ {c} پر '{n}' ریکارڈنگ {s} کی جائے؟",
    "Could not start recording: {e}": "ریکارڈنگ شروع نہیں ہو سکی: {e}",
    "No recording to play yet.": "چلانے کے لیے ابھی کوئی ریکارڈنگ نہیں۔",
    "Recording/playback problem: {e}": "ریکارڈنگ/پلے بیک کا مسئلہ: {e}",
    "Capture volume": "ریکارڈنگ والیوم",
    "Duration": "دورانیہ",
    "Peak {db} dBFS - CLIPPING: lower capture volume or boost":
        "چوٹی {db} dBFS - آواز پھٹ رہی ہے: ریکارڈنگ والیوم یا بوسٹ کم کریں",
    "No ALSA mixer for this device (e.g. Bluetooth/USB handled entirely by PipeWire).":
        "اس آلے کے لیے کوئی ALSA مکسر نہیں (مثلاً بلوٹوتھ/USB جو مکمل طور پر PipeWire سنبھالتا ہے)۔",
    "Jack detection: ": "جیک کی شناخت: ",
    "Hardware capture switch: {n}": "ہارڈویئر ریکارڈنگ سوئچ: {n}",
    "Exclusive capture inputs (one at a time): {n}. Change them with the capture source selector "
    "above.":
        "باری باری چلنے والے ریکارڈنگ ان پٹ (ایک وقت میں ایک): {n}۔ انہیں اوپر ریکارڈنگ ذریعہ سلیکٹر سے بدلیں۔",
    "(enumerated, uses amixer cset)": "(فہرستی کنٹرول، amixer cset استعمال ہوتا ہے)",
    "Could not analyse the recording: {e}": "ریکارڈنگ کا تجزیہ نہیں ہو سکا: {e}",
    "ON": "آن",
    "OFF": "آف",
    "Saved {f} · {s}s · peak {p} dBFS · RMS {r} dBFS": "محفوظ {f} · {s} سیکنڈ · چوٹی {p} dBFS · RMS {r} dBFS",
    "unplugged": "پلگ نکالا ہوا",
    "plugged in": "پلگ لگا ہوا",
    "empty": "خالی",
    # recording verdicts (core.levels.WavAnalysis.verdict)
    "Recording is empty - no audio data was captured.": "ریکارڈنگ خالی ہے - کوئی آڈیو ڈیٹا ریکارڈ نہیں ہوا۔",
    "Digital silence - the device delivered only zeros. The input is probably muted, the wrong "
    "capture source is selected, or nothing is plugged in.":
        "مکمل ڈیجیٹل خاموشی - آلے نے صرف صفر بھیجے۔ شاید ان پٹ خاموش ہے، غلط ریکارڈنگ ذریعہ منتخب ہے، "
        "یا کچھ بھی نہیں لگا۔",
    "Very low signal (only noise). Check the capture source, capture volume and that the "
    "microphone/cable is connected.":
        "بہت کمزور سگنل (صرف شور)۔ ریکارڈنگ ذریعہ، ریکارڈنگ والیوم اور مائیکروفون/کیبل کا کنکشن چیک کریں۔",
    "Signal is clipping (too loud). Lower capture volume or boost. If a line/amplifier output is "
    "connected, it may be far too hot for a mic input.":
        "آواز پھٹ رہی ہے (بہت اونچی)۔ ریکارڈنگ والیوم یا بوسٹ کم کریں۔ اگر لائن/ایمپلیفائر آؤٹ پٹ جڑا ہے "
        "تو وہ مائیک ان پٹ کے لیے بہت زیادہ طاقتور ہو سکتا ہے۔",
    "Audio signal detected - the recording path works.": "آڈیو سگنل ملا - ریکارڈنگ کا راستہ کام کر رہا ہے۔",

    # --- monitor page -----------------------------------------------------------
    "Continuously watches every recording device. Availability (is the device there?) and signal "
    "(is audio arriving?) are shown separately.":
        "ہر ریکارڈنگ آلے پر مسلسل نظر رکھتا ہے۔ دستیابی (کیا آلہ موجود ہے؟) اور سگنل (کیا آواز آ رہی ہے؟) "
        "الگ الگ دکھائے جاتے ہیں۔",
    "Monitoring options": "نگرانی کے اختیارات",
    "Desktop notification when an input disconnects or reconnects":
        "ان پٹ منقطع یا دوبارہ منسلک ہونے پر ڈیسک ٹاپ اطلاع",
    "Measure the signal on every input (needed for NO SIGNAL / ACTIVE)":
        "ہر ان پٹ پر سگنل ناپیں ('سگنل نہیں' / 'فعال' کے لیے ضروری)",
    "Send test notification": "ٹیسٹ اطلاع بھیجیں",
    "Event log": "واقعات کا ریکارڈ",
    "Save log…": "ریکارڈ محفوظ کریں…",
    "Save event log": "واقعات کا ریکارڈ محفوظ کریں",
    "<b>CONNECTED</b> - device present, signal not measured or still measuring · <b>ACTIVE</b> - "
    "audio above the threshold · <b>NO SIGNAL</b> - device present but silent (muted, wrong jack, "
    "source turned off) · <b>DISCONNECTED</b> - device removed or jack unplugged.":
        "<b>منسلک</b> - آلہ موجود، سگنل نہیں ناپا گیا یا ناپا جا رہا ہے · <b>فعال</b> - آواز حد سے اوپر · "
        "<b>سگنل نہیں</b> - آلہ موجود مگر خاموش (mute، غلط جیک، ذریعہ بند) · <b>منقطع</b> - آلہ ہٹا دیا "
        "گیا یا جیک سے پلگ نکالا گیا۔",
    "Device": "آلہ",
    "Level": "سطح",
    "Peak": "چوٹی",
    "Last seen": "آخری بار دیکھا",
    "Details": "تفصیل",
    "Test notification from AudioBridge Manager": "AudioBridge Manager کی طرف سے ٹیسٹ اطلاع",
    "Signal threshold": "سگنل کی حد",
    "NO SIGNAL after": "'سگنل نہیں' اتنی دیر بعد",
    "now": "ابھی",
    "muted": "خاموش",
    "signal not measured": "سگنل نہیں ناپا گیا",
    "measuring…": "ناپا جا رہا ہے…",
    "source is muted": "ذریعہ خاموش ہے",
    "device present, but no audio above threshold": "آلہ موجود ہے مگر حد سے اوپر کوئی آواز نہیں",
    "jack reports unplugged": "جیک بتا رہا ہے کہ پلگ نکلا ہوا ہے",
    "device removed": "آلہ ہٹا دیا گیا",
    "device removed from the audio server": "آلہ آڈیو سرور سے ہٹا دیا گیا",
    "audio server not reachable": "آڈیو سرور تک رسائی نہیں",

    # --- OBS page ---------------------------------------------------------------
    "Show [CONNECTED], [REMOVED] or [NO SIGNAL] next to your microphone in the OBS Audio Mixer.":
        "OBS آڈیو مکسر میں آپ کے مائیکروفون کے ساتھ [CONNECTED]، [REMOVED] یا [NO SIGNAL] دکھائیں۔",
    "OBS Studio status": "OBS Studio کی حالت",
    "Install / update OBS script": "OBS اسکرپٹ انسٹال / اپڈیٹ کریں",
    "Open OBS scripts folder": "OBS اسکرپٹس فولڈر کھولیں",
    "Copy script path": "اسکرپٹ کا راستہ کاپی کریں",
    "Re-check": "دوبارہ جانچیں",
    "How it works": "یہ کیسے کام کرتا ہے",
    OBS_HOWTO_HTML:
        "<p>OBS دوسرے پروگراموں کو اپنے آڈیو مکسر کے اندر کچھ بنانے کی اجازت نہیں دیتا۔ واحد قابلِ "
        "اعتماد طریقہ <b>OBS کے اندر چلنے والا OBS Python اسکرپٹ</b> ہے جو آڈیو ذریعہ کا نام بدلتا ہے - "
        "مکسر ذرائع کے نام ہی دکھاتا ہے، اس لیے ٹیگ مکسر <i>اور</i> Sources فہرست دونوں میں نظر آتا ہے "
        "(OBS دونوں کے لیے ایک ہی نام استعمال کرتا ہے)۔</p>"
        "<ol><li><b>OBS اسکرپٹ انسٹال / اپڈیٹ کریں</b> پر کلک کریں (اسکرپٹ OBS کے اپنے scripts فولڈر "
        "میں کاپی ہو جاتا ہے)۔</li>"
        "<li>OBS میں: <b>Tools → Scripts → +</b> اور <code>audiobridge_obs_status.py</code> منتخب کریں۔</li>"
        "<li>آپ کے OBS Flatpak میں Python اسکرپٹنگ پہلے سے کام کرتی ہے (اس کا اپنا Python ہے)۔</li>"
        "<li>ٹیگ کرنے کے لیے ذریعہ منتخب کریں (یا 'تمام آڈیو ان پٹ ذرائع' رہنے دیں)، اور چاہیں تو "
        "'Show [NO SIGNAL]' آن کریں۔</li>"
        "<li>اسکرپٹ ہٹانے (یا OBS بند کرنے) پر اصل نام بحال ہو جاتے ہیں۔</li></ol>"
        "<p><b>آلے کی موجودگی</b> ([CONNECTED]/[REMOVED]) اسکرپٹ خود <code>pactl</code> سے جانچتا ہے، جو "
        "Flatpak سینڈ باکس کے اندر PulseAudio ساکٹ کے ذریعے کام کرتا ہے (متبادل کے طور پر "
        "<code>flatpak-spawn --host</code>)۔ یہ AudioBridge Manager بند ہونے پر بھی کام کرتا ہے۔</p>"
        "<p><b>سگنل</b> ([NO SIGNAL]) OBS Python اسکرپٹ سے نہیں ناپا جا سکتا (OBS اپنے لیول میٹر Python "
        "اسکرپٹس کو نہیں دیتا)۔ اس لیے اسکرپٹ سطح AudioBridge Manager کی status فائل "
        "(<code>~/.local/state/audiobridge-manager/status.json</code>) سے پڑھتا ہے۔ [NO SIGNAL] صرف تب نظر "
        "آتا ہے جب AudioBridge Manager چل رہا ہو؛ ورنہ صرف [CONNECTED]/[REMOVED] دکھائے جاتے ہیں۔</p>"
        "<p><b>حد:</b> جب تک ذریعہ کے نام پر ٹیگ لگا ہو، سین کلیکشن وہی نام محفوظ کرتی ہے۔ اسکرپٹ لوڈ "
        "اور ان لوڈ ہوتے وقت اپنے ٹیگ ہٹا دیتا ہے، اس لیے نام خودکار طور پر بحال ہو جاتے ہیں۔</p>",
    "Live preview - what OBS will show": "براہِ راست جھلک - OBS کیا دکھائے گا",
    "Install OBS script": "OBS اسکرپٹ انسٹال کریں",
    "Installed to:\n{p}\n\nNow open OBS → Tools → Scripts → + and select it.":
        "یہاں انسٹال ہوا:\n{p}\n\nاب OBS میں Tools → Scripts → + کھولیں اور اسے منتخب کریں۔",
    "OBS Studio Flatpak (com.obsproject.Studio) was not found.": "OBS Studio Flatpak (com.obsproject.Studio) نہیں ملا۔",
    "Scripts folder: {p}": "اسکرپٹس فولڈر: {p}",
    "AudioBridge script installed: {s}": "AudioBridge اسکرپٹ انسٹال ہے: {s}",
    "AudioBridge script is not installed yet.": "AudioBridge اسکرپٹ ابھی انسٹال نہیں ہوا۔",
    "Another status script is loaded in OBS: {p}. Remove it in Tools → Scripts before adding the "
    "AudioBridge script, otherwise both rename the same sources. (The AudioBridge script also cleans "
    "up that script's [CONNECTED]/[REMOVED] tags.)":
        "OBS میں ایک اور اسٹیٹس اسکرپٹ لوڈ ہے: {p}۔ AudioBridge اسکرپٹ شامل کرنے سے پہلے اسے Tools → "
        "Scripts میں ہٹا دیں، ورنہ دونوں ایک ہی ذرائع کے نام بدلیں گے۔ (AudioBridge اسکرپٹ اُس اسکرپٹ کے "
        "[CONNECTED]/[REMOVED] ٹیگ بھی صاف کر دیتا ہے۔)",
    "Status file disabled in Settings - [NO SIGNAL] will not be available in OBS.":
        "ترتیبات میں status فائل بند ہے - OBS میں [NO SIGNAL] دستیاب نہیں ہوگا۔",
    "No status file yet.": "ابھی کوئی status فائل نہیں۔",
    "No input sources.": "کوئی ان پٹ ذریعہ نہیں۔",
    "Copy the AudioBridge status script into OBS's scripts folder? This only writes one file in your "
    "home folder; OBS settings are not changed. You still add it yourself in OBS → Tools → Scripts.":
        "کیا AudioBridge اسٹیٹس اسکرپٹ OBS کے scripts فولڈر میں کاپی کیا جائے؟ یہ آپ کے ہوم فولڈر میں صرف "
        "ایک فائل لکھتا ہے؛ OBS کی ترتیبات نہیں بدلتیں۔ اسے OBS → Tools → Scripts میں آپ خود شامل کریں گے۔",
    "OBS Studio Flatpak {v} is installed.": "OBS Studio Flatpak {v} انسٹال ہے۔",
    "OBS is running.": "OBS چل رہا ہے۔",
    "OBS is not running.": "OBS نہیں چل رہا۔",
    "up to date": "تازہ ترین",
    "outdated - click Install / update": "پرانا - انسٹال / اپڈیٹ پر کلک کریں",

    # --- output page ------------------------------------------------------------
    "Playback devices: choose the default output, port, volume and mute.":
        "پلے بیک آلات: طے شدہ آؤٹ پٹ، پورٹ، والیوم اور خاموشی منتخب کریں۔",
    "Output device": "آؤٹ پٹ آلہ",
    "Output port": "آؤٹ پٹ پورٹ",
    "Apply output port": "آؤٹ پٹ پورٹ لاگو کریں",
    "Volume and playback status": "والیوم اور پلے بیک کی حالت",
    "Play quiet test tone": "ہلکی ٹیسٹ آواز چلائیں",
    "Playing (an application is sending audio)": "چل رہا ہے (کوئی ایپلیکیشن آواز بھیج رہی ہے)",
    "Idle (open but nothing playing)": "غیر مصروف (کھلا ہے مگر کچھ نہیں چل رہا)",
    "Suspended (no application is using it)": "معطل (کوئی ایپلیکیشن استعمال نہیں کر رہی)",
    AMP_OUT_WARNING:
        "3.5 ملی میٹر ہیڈفون/لائن آؤٹ جیک آپ کے ایمپلیفائر کو آواز بھیج سکتا ہے۔ بدلنے یا سطح بڑھانے سے "
        "پہلے: ایمپلیفائر کا والیوم کم کریں، کمپیوٹر کا آؤٹ پٹ تقریباً 70٪ یا اس سے کم رکھیں، پھر "
        "ایمپلیفائر آہستہ آہستہ بڑھائیں۔ صرف ایمپلیفائر کے AUX / LINE IN میں لگائیں۔",
    "Output signal (what is being played):": "آؤٹ پٹ سگنل (جو چل رہا ہے):",
    "No output device found.": "کوئی آؤٹ پٹ آلہ نہیں ملا۔",
    "Playback status: ": "پلے بیک کی حالت: ",
    "Change default output": "طے شدہ آؤٹ پٹ تبدیل کریں",
    "Make '{d}' the default output for all applications?": "کیا '{d}' کو تمام ایپلیکیشنز کے لیے طے شدہ آؤٹ پٹ بنایا جائے؟",
    "Change output port": "آؤٹ پٹ پورٹ تبدیل کریں",
    "Switch '{d}' to '{p}'?": "کیا '{d}' کو '{p}' پر بدلا جائے؟",
    "Play test tone": "ٹیسٹ آواز چلائیں",
    "Play a quiet 440 Hz tone (1.5 s, -24 dBFS) on '{d}'.": "'{d}' پر ہلکی 440 Hz آواز چلائیں (1.5 سیکنڈ، -24 dBFS)۔",
    "Raise output volume": "آؤٹ پٹ والیوم بڑھائیں",
    "Raise '{d}' to {v}%? The headphone/line jack may be connected to your amplifier.":
        "کیا '{d}' کو {v}% تک بڑھایا جائے؟ ہیڈفون/لائن جیک آپ کے ایمپلیفائر سے جڑا ہو سکتا ہے۔",

    # --- safety page ------------------------------------------------------------
    "Read this before connecting your amplifier or changing inputs.":
        "ایمپلیفائر جوڑنے یا ان پٹ بدلنے سے پہلے یہ پڑھیں۔",
    "Line out, REC out and speaker out explained": "LINE OUT، REC OUT اور SPEAKER OUT کی وضاحت",
    "I have read and understood this safety guide": "میں نے یہ حفاظتی گائیڈ پڑھ اور سمجھ لی ہے",
    "<b>Never assume an amplifier output is safe for a microphone input.</b> A SPEAKER OUT can "
    "destroy the computer's audio input. LINE OUT and REC OUT need a LINE IN or an attenuator.":
        "<b>کبھی یہ فرض نہ کریں کہ ایمپلیفائر کا آؤٹ پٹ مائیکروفون ان پٹ کے لیے محفوظ ہے۔</b> "
        "SPEAKER OUT کمپیوٹر کا آڈیو ان پٹ تباہ کر سکتا ہے۔ LINE OUT اور REC OUT کے لیے LINE IN یا "
        "attenuator ضروری ہے۔",
    SAFETY_HTML: """
<h3>آپ کا سیٹ اپ</h3>
<p>آپ کا ایمپلیفائر 3.5 ملی میٹر AUX کیبل سے جڑا ہے اور لیپ ٹاپ میں <b>ایک مشترکہ ہیڈفون/مائیکروفون
جیک</b> ہے (4 پول TRRS، CTIA معیار)۔ ایک ہی ساکٹ آؤٹ پٹ اور مائیکروفون ان پٹ دونوں کا کام کرتا ہے، اس لیے
بہت اہم ہے کہ اس میں کیا لگا ہے اور کون سا موڈ منتخب ہے۔</p>

<h3>سگنل کی سطحیں - یہ کیوں اہم ہیں</h3>
<table border="0" cellpadding="4">
<tr><td><b>مائیکروفون لیول</b></td><td>تقریباً 0.001 سے 0.01 وولٹ (ملی وولٹ)۔ کومبو جیک کا مائیک ان پٹ یہی توقع کرتا ہے۔</td></tr>
<tr><td><b>LINE OUT</b></td><td>تقریباً 0.3 سے 2 وولٹ۔ دوسرے آلات کو آواز دینے کے لیے مقررہ یا والیوم کنٹرول والا آؤٹ پٹ۔
مائیک سگنل سے تقریباً 100 گنا زیادہ طاقتور - مائیک ان پٹ پر شدید بگاڑ، اور ان پٹ کا "plug-in power" (بائس وولٹیج) ذریعہ میں چلا جاتا ہے۔</td></tr>
<tr><td><b>REC OUT / TAPE OUT</b></td><td>لائن لیول (تقریباً 0.3 سے 1 وولٹ) <i>مقررہ</i> سطح پر، ریکارڈرز کے لیے۔
ایمپلیفائر کی آواز ریکارڈ کرنے کے لیے <b>یہی درست آؤٹ پٹ ہے</b> - مگر اسے LINE IN، USB آڈیو انٹرفیس یا attenuator چاہیے، براہِ راست مائیک ان پٹ نہیں۔</td></tr>
<tr><td><b>SPEAKER OUT</b></td><td>بڑھائی ہوئی طاقت: کئی وولٹ سے دسیوں وولٹ تک، اسپیکر چلانے کے کرنٹ کے ساتھ۔
<span style="color:#ef5350"><b>اسے کبھی کمپیوٹر کے کسی ان پٹ سے نہ جوڑیں۔</b></span> یہ ساؤنڈ کارڈ تباہ کر سکتا ہے، اور bridged ایمپلیفائر کی صورت میں خود ایمپلیفائر کو بھی نقصان پہنچ سکتا ہے۔</td></tr>
<tr><td><b>ہیڈفون آؤٹ</b></td><td>ایک چھوٹا پاور ایمپلیفائر - اسے لائن لیول یا اس سے زیادہ سمجھیں۔ ایمپلیفائر کا ہیڈفون جیک صرف attenuator کے ساتھ استعمال کریں۔</td></tr>
</table>

<h3>جوڑنے کے محفوظ طریقے</h3>
<ul>
<li><b>کمپیوٹر ← ایمپلیفائر (پلے بیک):</b> لیپ ٹاپ کا ہیڈفون جیک ← ایمپلیفائر کا AUX/LINE IN۔ پہلے ایمپلیفائر کا والیوم
<b>کم</b> کریں، لیپ ٹاپ کو تقریباً 50 سے 70٪ پر رکھیں، پھر ایمپلیفائر آہستہ بڑھائیں۔ 3 پول (TRS) اسٹیریو کیبل استعمال کریں؛
4 پول کیبل مائیک والے رابطے کو شارٹ کر سکتی ہے۔</li>
<li><b>ایمپلیفائر ← کمپیوٹر (ریکارڈنگ):</b> ایمپلیفائر کا REC OUT / TAPE OUT / PRE OUT استعمال کریں اور اسے
<b>USB آڈیو انٹرفیس یا LINE IN والے USB ساؤنڈ کارڈ</b> سے جوڑیں۔ کومبو جیک کے مائیک ان پٹ میں passive attenuator
(-30 سے -40 dB) صرف آخری حل ہے؛ معیار کم اور آواز مونو ہوگی۔</li>
<li>لائن لیول سگنل کے ساتھ کبھی مائیک <b>بوسٹ</b> استعمال نہ کریں۔</li>
<li>تمام والیوم کم سے کم کر کے، اور بہتر ہے ایمپلیفائر بند کر کے، کنکشن بنائیں۔</li>
</ul>

<h3>یہ ایپ کیا کرے گی اور کیا نہیں</h3>
<ul>
<li>یہ <b>صرف پڑھنے والی</b> تشخیص سے شروع ہوتی ہے - کھلنے پر کچھ نہیں بدلتا۔</li>
<li>روٹنگ یا ہارڈویئر کی ہر تبدیلی (طے شدہ آلہ، پورٹ، ALSA ریکارڈنگ ذریعہ، بوسٹ، ریکارڈنگ سوئچ) سے پہلے تصدیق مانگی
جاتی ہے اور اصل کمانڈ دکھائی جاتی ہے۔ جیک والا ان پٹ منتخب کرنے کے لیے واضح اقرار بھی ضروری ہے۔</li>
<li>یہ کبھی <code>sudo</code> نہیں چلاتی، سسٹم کی کنفیگریشن فائلیں نہیں بدلتی، اور والیوم کبھی 100٪ سے اوپر نہیں کرتی۔</li>
<li>یہ برقی طور پر نہیں جان سکتی کہ جیک میں کیا لگا ہے - جیک سینسنگ صرف یہ بتاتی ہے <i>کہ</i> پلگ لگا ہے، یہ نہیں کہ اس میں
مائیکروفون ہے یا اسپیکر سگنل۔</li>
</ul>
""",

    # --- settings ---------------------------------------------------------------
    "Appearance, language and monitoring options.": "ظاہری شکل، زبان اور نگرانی کے اختیارات۔",
    "Appearance": "ظاہری شکل",
    "Dark": "گہرا",
    "Light": "ہلکا",
    "Theme": "تھیم",
    "Language": "زبان",
    "Monitoring": "نگرانی",
    "Refresh interval": "تازہ کاری کا وقفہ",
    "Treat monitor sources (output loopbacks) as inputs": "مانیٹر ذرائع (آؤٹ پٹ لوپ بیک) کو ان پٹ سمجھیں",
    "Write status file for the OBS script (enables [NO SIGNAL] in OBS)":
        "OBS اسکرپٹ کے لیے status فائل لکھیں (OBS میں [NO SIGNAL] فعال کرتا ہے)",
    "Files": "فائلیں",
    "Open log folder": "لاگ فولڈر کھولیں",
    "Notification and signal-threshold options are on the Connection Monitor page.":
        "اطلاع اور سگنل کی حد کے اختیارات کنکشن مانیٹر صفحے پر ہیں۔",
    "Settings: {p}": "ترتیبات: {p}",
    "Log and diagnostics history: {p}": "لاگ اور تشخیصی تاریخ: {p}",
    "OBS status file: {p}": "OBS status فائل: {p}",

    # --- dialogs ----------------------------------------------------------------
    "Apply change": "تبدیلی لاگو کریں",
    "Cancel": "منسوخ",
    "The change could not be applied": "تبدیلی لاگو نہیں ہو سکی",
    "The following command will be run (no root, no shell):":
        "درج ذیل کمانڈ چلائی جائے گی (بغیر root، بغیر shell):",
}

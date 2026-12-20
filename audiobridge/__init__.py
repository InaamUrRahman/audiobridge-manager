"""AudioBridge Manager - audio device manager for PipeWire / ALSA desktops."""

APP_NAME = "AudioBridge Manager"
APP_ID = "audiobridge-manager"
__version__ = "1.0.0"

import logging as _logging

_logging.getLogger("audiobridge").addHandler(_logging.NullHandler())

#!/usr/bin/env python3
"""AudioBridge Manager launcher.  Usage:  python3 main.py [--page input] [--diagnose]"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from audiobridge.app import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())

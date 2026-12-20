import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from audiobridge.core.runner import CommandResult, CommandRunner  # noqa: E402


def fixture(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


class FakeExecutor:
    """Maps argument tuples (or prefixes) to canned outputs and records calls."""

    def __init__(self, responses=None):
        self.responses = responses or {}
        self.calls = []

    def __call__(self, args, timeout=5.0):
        self.calls.append(list(args))
        key = tuple(args)
        for k, v in self.responses.items():
            if key == k or key[: len(k)] == k:
                if isinstance(v, CommandResult):
                    return v
                return CommandResult(list(args), 0, v, "")
        return CommandResult(list(args), 1, "", "not mocked: " + " ".join(args))


def fake_runner(responses=None):
    ex = FakeExecutor(responses)
    return CommandRunner(executor=ex), ex

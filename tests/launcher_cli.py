"""Subprocess fixture for Windows CLI and browser tests. No operator profile or vault."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aegis
from launcher import runtime


def forbidden(*_):
    raise AssertionError("Credential Manager is forbidden in tests")


def run() -> int:
    temp = Path(sys.argv.pop(1)).resolve(strict=True)
    if not temp.name.startswith("aegis-test-"):
        return 2
    aegis.user_home = lambda _: temp / "test profile"
    aegis.WindowsStore = forbidden
    supervise = runtime.supervise

    def controlled(service):
        # Optional synthetic browser test bearer arrives only via an anonymous pipe.
        test_value = sys.stdin.readline().strip()
        if test_value:
            service.dashboard = test_value
        supervise(service, browser=lambda url: print("OPEN " + url, flush=True))

    runtime.supervise = controlled
    return aegis.main()


if __name__ == "__main__":
    sys.exit(run())

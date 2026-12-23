"""Subprocess fixture for Windows CLI and browser tests. No operator profile or vault."""
from pathlib import Path
from queue import Empty, Queue
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aegis
from launcher import approval, runtime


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
        # Only this fixture maps the test parent's anonymous pipe to simulated
        # desktop decisions. Neither bearer nor manual code leaves the service.
        commands = Queue()

        def read():
            for line in sys.stdin:
                commands.put(line.strip())

        def press():
            try:
                action = commands.get_nowait()
            except Empty:
                return ""
            if action == "revoke":
                approval.confirm = lambda message: "Sign out all" in message
                return "l"
            if action == "deny" or action.startswith("approve "):
                approval.confirm = lambda message: (action.startswith("approve ") and
                                                     action[8:] in message.replace(" ", ""))
                return "a"
            return ""

        def opened(url):
            print("OPEN " + url, flush=True)
            read()

        supervise(service, browser=opened, key=press)

    runtime.supervise = controlled
    return aegis.main()


if __name__ == "__main__":
    sys.exit(run())

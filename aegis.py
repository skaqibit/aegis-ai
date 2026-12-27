"""Windows entry point. Run with the checkout's isolated Python (-IB)."""
import argparse
import logging
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

try:
    from launcher import LaunchError
    from launcher.control import Control, installation_id, user_home
    from launcher.runtime import Service, start
    from launcher.vault import Provider, WindowsStore, configure, optional_provider
except (ImportError, SyntaxError, OSError):
    if __name__ != "__main__":
        raise
    sys.exit("Launcher files unavailable. Check the trusted checkout and run diagnose.py per README.md.")


class Arguments(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        # Do not echo rejected arguments, even for an accidental key paste.
        self.exit(2, "Invalid options. Use --help. Enter credentials only through Configure-AEGIS.cmd.\n")


def isolate_environment(compatibility: bool) -> tuple[Provider | None, str | None]:
    # Affect only this invocation. Never hand provider variables to the browser.
    key = model = ""
    scan = None
    enabled = False
    if compatibility:
        key = os.getenv("GEMINI_API_KEY", "").strip()
        model = os.getenv("GEMINI_MODEL", "").strip()
        enabled = os.getenv("AEGIS_GEMINI_ENABLED") == "1"
        scan = os.getenv("AEGIS_SCAN_KEY") or None
    keep = {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
            "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMDATA", "COMMONPROGRAMFILES",
            "HOMEDRIVE", "HOMEPATH", "SYSTEMDRIVE", "COMSPEC", "PROCESSOR_ARCHITECTURE"}
    for name in list(os.environ):
        if name.upper() not in keep:
            del os.environ[name]
    if key:
        try:
            return Provider(key, model, enabled), scan
        except ValueError:
            print("Invalid provider configuration. Starting local-only.")
    return None, scan


def main() -> int:
    if sys.platform != "win32":
        print("Use Windows and the checkout's .venv.")
        return 1
    parser = Arguments(allow_abbrev=False)
    parser.add_argument("action", choices=["start", "stop", "status", "configure"])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Skip Credential Manager and disable Gemini")
    mode.add_argument("--environment", action="store_true", help="Read provider and optional scan key from environment")
    parser.add_argument("--port", type=int, default=0, help="0 selects a free loopback port")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        os.chdir(ROOT)
        if not 0 <= args.port <= 65535 or 0 < args.port < 1024:
            raise LaunchError("Use port 0 or a port between 1024 and 65535.")
        provider, scan = isolate_environment(args.action == "start" and args.environment)
        installation = installation_id(ROOT)
        if args.action == "configure":
            if not sys.stdin.isatty() or not sys.stdout.isatty():
                raise LaunchError("Use Configure-AEGIS.cmd in a private interactive console.")
            configure(WindowsStore(installation))
            return 0
        control = Control(user_home(installation))
        if args.action == "status":
            print("AEGIS launcher:", control.request("status")[1])
        elif args.action == "stop":
            control.stop()
            print("No active instance remains from this request.")
        else:
            def load() -> Provider | None:
                if args.environment or args.offline:
                    return provider
                try:
                    store = WindowsStore(installation)
                except OSError:
                    print("Windows Credential Manager unavailable. Starting local-only.")
                    return None
                return optional_provider(store)

            start(Service(ROOT, control, args.port, load, scan))
        return 0
    except KeyboardInterrupt:
        print("Cancelled.")
        return 1
    except LaunchError as exc:
        print(str(exc))
    except Exception:
        print("AEGIS could not complete the operation. Check Windows profile access and setup.")
    if args.action == "start":
        mode_flag = " --environment" if args.environment else ""
        print(r"Offline checks from the checkout root: .\.venv\Scripts\python.exe -IBS .\diagnose.py" + mode_flag)
    return 1


if __name__ == "__main__":
    sys.exit(main())

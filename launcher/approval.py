"""Private desktop actions. Nothing in this module is callable over HTTP."""
import ctypes
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backend.app.services.pairing import Pairing


def confirm(message: str) -> bool:
    # MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2 | MB_TOPMOST, IDYES only.
    return ctypes.windll.user32.MessageBoxW(None, message, "AEGIS AI | Launcher", 0x40134) == 6


def review(owner: "Pairing", origin: str, command: str) -> None:
    try:
        if command == "l":
            if confirm(f"Sign out all AEGIS sessions at {origin} and cancel pending requests?"):
                owner.revoke_all()
                print("Sessions revoked. Configured API keys remain valid.")
        elif command == "m":
            value = owner.manual_code()
            ctypes.windll.user32.MessageBoxW(
                None, f"One-use dashboard code for {origin}\n\n{value}\n\n"
                "Expires in 60 seconds. Type it only into Manual sign-in. Close this dialog promptly.",
                "AEGIS AI | Manual sign-in", 0x40000)
        elif command == "a":
            prompt = owner.next_prompt()
            if prompt is None:
                print("No pending request. Start sign-in in your browser first.")
                return
            allowed = confirm(
                f"Allow {prompt.scope} access at {origin}?\n\n"
                f"Comparison code    {prompt.code[:4]}  {prompt.code[4:]}\n\n"
                "Only choose Yes if YOU started sign-in and the address, scope and code match. "
                "Otherwise choose No.")
            owner.decide(prompt, allowed)
            print("Request approved." if allowed else "Request denied.")
    except Exception:
        print("Request expired or unavailable. Check the launcher and start again.")

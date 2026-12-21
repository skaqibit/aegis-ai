"""Single-operator Windows launcher. No service starts at import time."""


class LaunchError(Exception):
    """Only static, operator-safe diagnostics belong here."""

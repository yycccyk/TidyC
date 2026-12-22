"""Path safety policy — refuse to delete critical system locations."""

from __future__ import annotations

import os
from pathlib import Path

# Exact path prefixes that must never be wiped wholesale.
PROTECTED_PREFIXES = (
    r"C:\Windows\System32",
    r"C:\Windows\SysWOW64",
    r"C:\Windows\WinSxS",
    r"C:\Windows\Boot",
    r"C:\Windows\Fonts",
    r"C:\Program Files",
    r"C:\Program Files (x86)",
    r"C:\Users\Default",
    r"C:\ProgramData\Microsoft\Windows\Start Menu",
)

# File names that must never be deleted even if under a scanned folder.
PROTECTED_FILENAMES = {
    "ntuser.dat",
    "ntuser.dat.log",
    "usrclass.dat",
    "desktop.ini",  # keep folder identity; soft protect
}

# Allowed system cleanup roots (exceptions to protected prefixes when exact match).
ALLOWED_SYSTEM_PATHS = (
    r"C:\Windows\Temp",
    r"C:\Windows\Logs",
    r"C:\Windows\SoftwareDistribution\Download",
    r"C:\Windows\Prefetch",
    r"C:\Windows\minidump",
    r"C:\Windows\MEMORY.DMP",
)


def normalize(path: str | Path) -> str:
    return os.path.normcase(os.path.abspath(str(path)))


def is_protected(path: str | Path) -> bool:
    """Return True if path must not be deleted."""
    p = normalize(path)
    name = os.path.basename(p).lower()

    if name in PROTECTED_FILENAMES and name != "desktop.ini":
        return True

    # Explicitly allow known safe system cleanup targets.
    for allowed in ALLOWED_SYSTEM_PATHS:
        a = normalize(allowed)
        if p == a or p.startswith(a + os.sep):
            return False

    for prefix in PROTECTED_PREFIXES:
        pref = normalize(prefix)
        if p == pref or p.startswith(pref + os.sep):
            # Allow files under Temp / Logs already handled above.
            return True

    # Never delete drive roots.
    if p.endswith(":") or (len(p) <= 3 and p.endswith(":" + os.sep)):
        return True

    return False


def filter_safe_paths(paths: list[str]) -> tuple[list[str], list[str]]:
    """Split into (safe, blocked)."""
    safe: list[str] = []
    blocked: list[str] = []
    for path in paths:
        if is_protected(path):
            blocked.append(path)
        else:
            safe.append(path)
    return safe, blocked


def path_exists_on_c(path: str | Path) -> bool:
    p = Path(path)
    try:
        resolved = p.resolve()
    except OSError:
        return False
    drive = resolved.drive.upper()
    return drive == "C:" and resolved.exists()

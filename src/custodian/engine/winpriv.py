"""Windows privilege helpers — elevation, attributes, ownership."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def is_elevated() -> bool:
    """True when the process has an elevated admin token."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes

        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return False


def clear_file_attributes(path: str) -> None:
    """Clear readonly/system/hidden so delete can succeed."""
    if sys.platform != "win32":
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass
        return
    try:
        import ctypes

        # FILE_ATTRIBUTE_NORMAL = 0x80
        ctypes.windll.kernel32.SetFileAttributesW(str(path), 0x80)
    except Exception:  # noqa: BLE001
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass


def clear_tree_attributes(root: str, *, limit: int = 8000) -> None:
    """Best-effort attribute clear on a file or directory tree."""
    p = Path(root)
    if not p.exists():
        return
    clear_file_attributes(str(p))
    if not p.is_dir():
        return
    n = 0
    try:
        for dirpath, _dirnames, filenames in os.walk(root):
            clear_file_attributes(dirpath)
            for name in filenames:
                clear_file_attributes(os.path.join(dirpath, name))
                n += 1
                if n >= limit:
                    return
    except OSError:
        return


def try_claim_path(path: str) -> bool:
    """
    Take ownership and grant Administrators full control.
    Only useful when already elevated. Returns True if commands ran.
    """
    if sys.platform != "win32" or not is_elevated():
        return False
    if not Path(path).exists():
        return False
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.run(
            ["takeown", "/f", path, "/r", "/d", "y"],
            check=False,
            capture_output=True,
            creationflags=flags,
            timeout=120,
        )
        subprocess.run(
            ["icacls", path, "/grant", "Administrators:F", "/t", "/c", "/q"],
            check=False,
            capture_output=True,
            creationflags=flags,
            timeout=120,
        )
        clear_tree_attributes(path)
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False


def relaunch_as_admin() -> bool:
    """
    Relaunch this app elevated via UAC. Returns True if ShellExecute started
    a new process (caller should exit).
    """
    if sys.platform != "win32" or is_elevated():
        return False
    try:
        import ctypes

        if getattr(sys, "frozen", False):
            executable = sys.executable
            params = " ".join(f'"{a}"' if " " in a else a for a in sys.argv[1:])
            workdir = str(Path(executable).resolve().parent)
            rc = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", executable, params, workdir, 1
            )
            return int(rc) > 32

        # Non-frozen: elevate via cmd so PYTHONPATH survives UAC relaunch
        root = Path(__file__).resolve().parents[3]
        src = Path(__file__).resolve().parents[2]
        py = sys.executable
        # Prefer packaged exe if present (has admin manifest)
        for name in ("TidyC.exe", "Custodian.exe", "CustodianApp.exe"):
            exe = root / "dist" / name
            if exe.exists():
                rc = ctypes.windll.shell32.ShellExecuteW(
                    None, "runas", str(exe), "", str(root), 1
                )
                return int(rc) > 32

        cmdline = (
            f'/c set "PYTHONPATH={src}" && '
            f'start "" "{py}" -m custodian'
        )
        rc = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", "cmd.exe", cmdline, str(root), 1
        )
        return int(rc) > 32
    except Exception:  # noqa: BLE001
        return False

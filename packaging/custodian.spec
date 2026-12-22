# -*- mode: python ; coding: utf-8 -*-
# One-file exe: pyinstaller packaging/custodian.spec

from pathlib import Path

block_cipher = None
root = Path(SPECPATH).parent
src = root / "src"

a = Analysis(
    [str(src / "custodian" / "main.py")],
    pathex=[str(src)],
    binaries=[],
    datas=[],
    hiddenimports=[
        "custodian.cleaners.apps.browsers",
        "custodian.cleaners.apps.office",
        "custodian.cleaners.apps.vscode",
        "custodian.cleaners.apps.wecom",
        "custodian.cleaners.apps.doubao",
        "custodian.cleaners.apps.downloads",
        "custodian.cleaners.apps.wechat",
        "custodian.cleaners.apps.qq",
        "custodian.cleaners.windows.temp",
        "custodian.cleaners.windows.recycle",
        "custodian.cleaners.windows.updates",
        "custodian.cleaners.windows.hibernate",
        "custodian.cleaners.windows.dumps",
        "custodian.cleaners.windows.logs",
        "custodian.cleaners.windows.cache",
        "custodian.cleaners.windows.dotnet",
        "send2trash",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["PySide6", "PyQt6", "PyQt5"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="Custodian",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    manifest=str(root / "packaging" / "admin.manifest"),
)

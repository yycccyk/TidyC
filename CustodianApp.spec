# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['src/custodian/main.py'],
    pathex=['src'],
    binaries=[],
    datas=[],
    hiddenimports=['custodian.cleaners.apps.browsers', 'custodian.cleaners.apps.office', 'custodian.cleaners.apps.vscode', 'custodian.cleaners.apps.wecom', 'custodian.cleaners.apps.doubao', 'custodian.cleaners.apps.downloads', 'custodian.cleaners.apps.wechat', 'custodian.cleaners.apps.qq', 'custodian.cleaners.windows.temp', 'custodian.cleaners.windows.recycle', 'custodian.cleaners.windows.updates', 'custodian.cleaners.windows.hibernate', 'custodian.cleaners.windows.dumps', 'custodian.cleaners.windows.logs', 'custodian.cleaners.windows.cache', 'custodian.cleaners.windows.dotnet'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['PySide6', 'PyQt6'],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='CustodianApp',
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
    manifest='packaging/admin.manifest',
)

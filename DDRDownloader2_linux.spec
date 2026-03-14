# -*- mode: python ; coding: utf-8 -*-
# Linux/Raspberry Pi spec for DDRDownloaderGui (GUI version)

a = Analysis(
    ['DDRDownloader2.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['requests', 'tkinter'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='DDRDownloaderGui',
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
)

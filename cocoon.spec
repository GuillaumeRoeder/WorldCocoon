# -*- mode: python ; coding: utf-8 -*-
"""Spec PyInstaller de Cocoon : build onefile (Windows .exe + Linux) avec TOUTES les resources embarquées.

Lancer depuis la racine du dépôt :  pyinstaller cocoon.spec --clean --noconfirm
Le binaire sort dans dist/Cocoon(.exe). Tout cocoon/resources/ (logos, styles QSS,
dictionnaires du correcteur) est embarqué via datas -> les chemins en Path(__file__)
continuent de fonctionner en mode gelé (sys._MEIPASS).
"""

from pathlib import Path

ROOT = Path(SPECPATH)

block_cipher = None

a = Analysis(
    ["cocoon_entry.py"],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[("cocoon/resources", "cocoon/resources")],
    hiddenimports=["spylls"],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter"],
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
    a.datas,
    [],
    name="Cocoon",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="cocoon/resources/logos/logo.ico",
)

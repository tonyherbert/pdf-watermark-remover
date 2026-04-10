# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec — fonctionne sur macOS et Windows.
Usage :
    pyinstaller main.spec
"""
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

# ── Données binaires nécessaires aux bibliothèques natives ───────────────────
datas = []
datas += collect_data_files("pikepdf")
datas += collect_data_files("fitz")        # PyMuPDF

# ── Analyse ──────────────────────────────────────────────────────────────────
a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[
        # Packages internes
        "watermark",
        "watermark.core",
        "watermark.api",
        "watermark.cli",
        "app",
        "app.utils",
        "app.workers",
        "app.dialogs",
        "app.window",
        # Dépendances qui peuvent manquer à l'analyse statique
        "pikepdf._core",
        "fitz",
        "PyQt5.sip",
        "PyQt5.QtPrintSupport",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "scipy"],
    noarchive=False,
)

pyz = PYZ(a.pure)

# ── Exécutable ───────────────────────────────────────────────────────────────
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PDF Watermark Remover",
    debug=False,
    strip=False,
    upx=False,          # UPX peut casser pikepdf/fitz sur certains systèmes
    console=False,      # Pas de fenêtre console
    icon="docs/icon.icns" if (sys.platform == "darwin" and __import__("os").path.exists("docs/icon.icns")) else None,
)

# ── Dossier de collecte (bibliothèques natives, Qt plugins…) ─────────────────
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="PDF Watermark Remover",
)

# ── Bundle macOS .app ────────────────────────────────────────────────────────
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="PDF Watermark Remover.app",
        icon="docs/icon.icns" if __import__("os").path.exists("docs/icon.icns") else None,
        bundle_identifier="com.yourname.pdf-watermark-remover",
        info_plist={
            "NSHighResolutionCapable": True,
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleName": "PDF Watermark Remover",
            "NSRequiresAquaSystemAppearance": False,   # support Dark Mode
        },
    )

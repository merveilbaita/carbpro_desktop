# -*- mode: python ; coding: utf-8 -*-
# ============================================================
#  GestionCarburantPro.spec
#  PyInstaller spec file — génère un dossier dist/GestionCarburantPro
#  contenant GestionCarburantPro.exe + toutes les dépendances.
# ============================================================

import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# ── Dossier racine du projet ──────────────────────────────────
ROOT = os.path.dirname(os.path.abspath(SPEC))

# ── Données à inclure (assets, thèmes customtkinter…) ─────────
added_datas = []

# Thèmes et images de customtkinter
added_datas += collect_data_files("customtkinter")

# Dossier assets (logo entreprise)
assets_dir = os.path.join(ROOT, "assets")
if os.path.exists(assets_dir):
    added_datas.append((assets_dir, "assets"))

# Dossier rapports (créé vide au premier lancement)
rapports_dir = os.path.join(ROOT, "rapports")
os.makedirs(rapports_dir, exist_ok=True)
added_datas.append((rapports_dir, "rapports"))

# Dossier backups (créé vide)
backups_dir = os.path.join(ROOT, "backups")
os.makedirs(backups_dir, exist_ok=True)
added_datas.append((backups_dir, "backups"))

# ReportLab fonts
added_datas += collect_data_files("reportlab")

# ── Sous-modules cachés (imports dynamiques) ──────────────────
hidden = []
hidden += collect_submodules("customtkinter")
hidden += collect_submodules("reportlab")
hidden += collect_submodules("PIL")
hidden += [
    "openpyxl",
    "openpyxl.cell._writer",
    "pandas",
    "tkinter",
    "tkinter.ttk",
    "tkinter.messagebox",
    "sqlite3",
    "hashlib",
    "threading",
    "shutil",
    "subprocess",
    "ast",
]

# ── Analysis ──────────────────────────────────────────────────
a = Analysis(
    [os.path.join(ROOT, "main.py")],
    pathex=[ROOT],
    binaries=[],
    datas=added_datas,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["matplotlib", "scipy", "numpy", "IPython", "jupyter"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="GestionCarburantPro",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # Pas de fenêtre console noire
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # icon="assets\\icon.ico",   # Décommenter si tu as une icône .ico
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="GestionCarburantPro",
)

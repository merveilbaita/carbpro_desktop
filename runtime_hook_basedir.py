"""
runtime_hook_basedir.py
-----------------------
Corrige le chemin de base de l'application quand elle tourne
en mode "frozen" (PyInstaller exe).

Sans ce hook, os.path.dirname(__file__) pointe vers un dossier
temporaire _MEIxxx au lieu du dossier d'installation.
"""
import sys
import os

if getattr(sys, "frozen", False):
    # On est dans l'exe PyInstaller
    # sys._MEIPASS = dossier temporaire des ressources embarquées
    # sys.executable = chemin de l'exe lui-même
    os.environ["GESTION_CARBURANT_BASE"] = os.path.dirname(sys.executable)

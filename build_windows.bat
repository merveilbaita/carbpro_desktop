@echo off
chcp 65001 >nul
echo.
echo ============================================================
echo   GestionCarburantPro — Script de compilation Windows
echo ============================================================
echo.

REM ── Vérifier Python ──────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python n'est pas installe ou pas dans le PATH.
    echo Installez Python depuis https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [1/4] Installation des dependances...
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo [ERREUR] Echec installation des dependances.
    pause
    exit /b 1
)

echo [2/4] Installation de PyInstaller...
pip install pyinstaller --quiet
if errorlevel 1 (
    echo [ERREUR] Echec installation PyInstaller.
    pause
    exit /b 1
)

echo [3/4] Nettoyage des anciens builds...
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"

echo [4/4] Compilation en cours (peut prendre 2-5 minutes)...
echo.
pyinstaller GestionCarburantPro.spec --noconfirm --clean

if errorlevel 1 (
    echo.
    echo [ERREUR] La compilation a echoue. Voir les messages ci-dessus.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo   SUCCES !
echo   Executable dans : dist\GestionCarburantPro\
echo   Lancez : dist\GestionCarburantPro\GestionCarburantPro.exe
echo ============================================================
echo.

REM Ouvrir le dossier dist automatiquement
explorer dist\GestionCarburantPro

pause

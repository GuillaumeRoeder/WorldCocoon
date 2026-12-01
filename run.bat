@echo off
cd /d "%~dp0"
set "PYCMD="
for %%v in (3.15 3.14 3.13 3.12 3.11 3.10) do (
    if not defined PYCMD (
        py -%%v -c "import sys; assert sys.version_info >= (3, 10)" 2>nul && set "PYCMD=py -%%v"
    )
)
if not defined PYCMD (
    python -c "import sys; assert sys.version_info >= (3, 10)" 2>nul && set "PYCMD=python"
)
if not defined PYCMD (
    echo [ERREUR] Python 3.10+ introuvable - installez Python 3.11+ depuis https://www.python.org/downloads/ en cochant "Add python.exe to PATH" - puis relancez run.bat
    pause
    exit /b 1
)
echo [OK] Utilisation de %PYCMD%
if exist .venv (
    .venv\Scripts\python.exe -c "import sys; assert sys.version_info >= (3, 10)" 2>nul || (rmdir /s /q .venv & %PYCMD% -m venv .venv)
) else (
    %PYCMD% -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip >nul
pip install -r requirements.txt
python -m cocoon

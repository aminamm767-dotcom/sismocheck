@echo off
REM SismoCheck v0.3 — lanceur Windows (double-clic).
REM Demarre le serveur Flask sur http://127.0.0.1:5000 et ouvre le navigateur.
REM Si le venv ou les dependances manquent, ils sont installes
REM automatiquement (internet requis une seule fois pour pip).
setlocal
cd /d %~dp0
echo SismoCheck v0.3 - demarrage...

REM Nettoyage des dossiers temporaires sismocheck_web_* de plus de 24 h.
python -c "import shutil,time,tempfile; from pathlib import Path; d=Path(tempfile.gettempdir()); [shutil.rmtree(p, ignore_errors=True) for p in d.glob('sismocheck_web_*') if p.is_dir() and time.time()-p.stat().st_mtime > 86400]" 2>nul

REM 1. Python doit exister.
python --version >nul 2>&1
if errorlevel 1 (
  echo Python est introuvable. Installez Python 3.11 ou plus recent
  echo depuis https://www.python.org (cochez "Add python to PATH"),
  echo puis relancez lancer.bat.
  pause
  exit /b 1
)

REM 2. Creer le venv s'il manque.
if not exist .venv\Scripts\python.exe (
  echo Creation de l'environnement (.venv)...
  python -m venv .venv
  if errorlevel 1 (
    echo Echec de la creation du venv. Essayez en administrateur ou
    echo reinstallez Python avec l'option "Add python to PATH".
    pause
    exit /b 1
  )
)
set PY=.venv\Scripts\python.exe

REM 3. Installer les dependances si Flask (ou fpdf2) manque.
%PY% -c "import flask, fpdf" 2>nul
if errorlevel 1 (
  echo Installation des dependances (Flask, fpdf2, pytest)...
  %PY% -m pip install --upgrade pip >nul 2>&1
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Echec de l'installation. Verifiez votre connexion internet puis
    echo relancez lancer.bat, ou installez a la main :
    echo   %PY% -m pip install -r requirements.txt
    pause
    exit /b 1
  )
)

REM 4. pythonnet (optionnel, mais requis pour extraire un .rtd avec Robot).
%PY% -c "import clr" 2>nul
if errorlevel 1 (
  echo Installation de pythonnet (extraction Robot)...
  %PY% -m pip install pythonnet >nul 2>&1
  if errorlevel 1 (
    echo Attention : pythonnet n'a pas pu etre installe. L'application
    echo demarrera quand meme, mais l'extraction .rtd echouera tant que
    echo pythonnet manque. Reessayez plus tard :
    echo   %PY% -m pip install pythonnet
  )
)

REM Refuser une seconde instance si le port 5000 est deja occupe.
powershell -NoProfile -Command "$t=New-Object System.Net.Sockets.TcpClient; try { $t.Connect('127.0.0.1',5000); Write-Host 'SismoCheck est deja en cours (http://127.0.0.1:5000). Fermez l''autre fenetre avant de relancer.'; exit 1 } catch { exit 0 }"
if errorlevel 1 (
  pause
  exit /b 1
)

start /b "" %PY% -m sismocheck.web.app

REM Attendre le port (max 15 s) puis ouvrir le navigateur.
powershell -NoProfile -Command "$ok=$false; for ($i=0; $i -lt 15; $i++) { try { $null=Invoke-WebRequest -UseBasicParsing http://127.0.0.1:5000/api/etat -TimeoutSec 1; $ok=$true; break } catch { Start-Sleep 1 } }; if ($ok) { Start-Process http://127.0.0.1:5000 } else { Write-Host 'Le serveur n''a pas demarre.'; exit 1 }"
if errorlevel 1 (
  pause
  exit /b 1
)

echo SismoCheck tourne sur http://127.0.0.1:5000 - fermez cette fenetre pour arreter.
pause >nul

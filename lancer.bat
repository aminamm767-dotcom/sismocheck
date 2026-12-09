@echo off
REM SismoCheck v0.3 — lanceur Windows (double-clic).
REM Demarre le serveur Flask sur http://127.0.0.1:5000 et ouvre le navigateur.
setlocal
cd /d %~dp0
echo SismoCheck v0.3 - demarrage...

REM Nettoyage des dossiers temporaires sismocheck_web_* de plus de 24 h.
python -c "import shutil,time,tempfile; from pathlib import Path; d=Path(tempfile.gettempdir()); [shutil.rmtree(p, ignore_errors=True) for p in d.glob('sismocheck_web_*') if p.is_dir() and time.time()-p.stat().st_mtime > 86400]" 2>nul

if exist .venv\Scripts\python.exe (
  set PY=.venv\Scripts\python.exe
) else (
  set PY=python
)
%PY% -c "import flask" 2>nul
if errorlevel 1 (
  echo Dependances manquantes. Installez-les d'abord :
  echo   %PY% -m pip install -r requirements.txt
  pause
  exit /b 1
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

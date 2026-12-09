#!/bin/sh
# SismoCheck v0.3 — lanceur Linux/Mac (moteur + exemples, sans Robot).
# Démarre le serveur Flask sur http://127.0.0.1:5000 et ouvre le navigateur.
# Si le venv ou les dépendances manquent, ils sont installés automatiquement
# (internet requis une seule fois pour pip).
set -e
cd "$(dirname "$0")"
echo "SismoCheck v0.3 - démarrage..."

# Nettoyage des dossiers temporaires sismocheck_web_* de plus de 24 h.
python3 -c "import shutil,time,tempfile; from pathlib import Path; d=Path(tempfile.gettempdir()); [shutil.rmtree(p, ignore_errors=True) for p in d.glob('sismocheck_web_*') if p.is_dir() and time.time()-p.stat().st_mtime > 86400]" 2>/dev/null || true

# 1. Créer le venv s'il manque.
if [ ! -x .venv/bin/python ]; then
  echo "Création de l'environnement (.venv)..."
  python3 -m venv .venv
fi
PY=.venv/bin/python

# 2. Installer les dépendances si Flask (ou fpdf2) manque.
if ! $PY -c "import flask, fpdf" 2>/dev/null; then
  echo "Installation des dépendances (Flask, fpdf2, pytest)..."
  $PY -m pip install --upgrade pip >/dev/null 2>&1 || true
  $PY -m pip install -r requirements.txt
fi

# Refuser une seconde instance si le port 5000 est déjà occupé.
if curl -s -o /dev/null http://127.0.0.1:5000/api/etat 2>/dev/null; then
  echo "SismoCheck est déjà en cours (http://127.0.0.1:5000)."
  exit 1
fi

$PY -m sismocheck.web.app &
SRV=$!
trap 'kill $SRV 2>/dev/null || true' EXIT INT TERM

# Attendre le port (max 15 s) puis ouvrir le navigateur.
for i in $(seq 1 15); do
  curl -s -o /dev/null http://127.0.0.1:5000/api/etat 2>/dev/null && break
  sleep 1
done
(xdg-open http://127.0.0.1:5000 2>/dev/null || open http://127.0.0.1:5000 2>/dev/null || true) &

echo "SismoCheck tourne sur http://127.0.0.1:5000 — Ctrl+C pour arrêter."
wait $SRV

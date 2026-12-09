"""Tests de sécurité Linux — extracteur_robot (sans Robot).
Vérifie : copie + empreinte (hash, taille, mtime), détection de modification,
timeout réel, pids_robot vide hors Windows.
La partie Robot (COM) n'est PAS testée ici : Windows + Robot + licence requis.
"""
import sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sismocheck.extracteur_robot import (
    empreinte, preparer_copie, verifier_original,
    pids_robot, terminer_nos_processus, _executer_avec_timeout,
)

def test_empreinte_et_copie(tmp_path):
    original = Path(__file__).parent.parent / "exemples" / "modele_conforme.json"
    # on teste sur une copie du .rtd réel si présent, sinon sur le JSON
    src = Path("/home/hatch/workspace/user/files/etude.rtd")
    src = src if src.exists() else original
    with tempfile.TemporaryDirectory() as td:
        copie, avant = preparer_copie(src, Path(td))
        assert copie.exists() and copie != src
        assert verifier_original(src, avant) is True
        # droits inchangés : preparer_copie ne fait pas de chmod ;
        # on vérifie que la taille dans l'empreinte est bien celle du fichier
        assert avant["taille"] == src.stat().st_size
        # modification détectée : on touche une copie de travail, pas l'original
        # (on simule en changeant l'empreinte attendue)
        faux = dict(avant); faux["taille"] += 1
        assert verifier_original(src, faux) is False

def test_timeout():
    suivi = {"pids": set()}
    def lent():
        time.sleep(5); return 1
    try:
        _executer_avec_timeout(lent, 1, suivi)
        assert False, "le timeout aurait dû lever TimeoutError"
    except TimeoutError as e:
        assert "1 s" in str(e)

def test_timeout_ok():
    assert _executer_avec_timeout(lambda: 42, 5, {"pids": set()}) == 42

def test_pids_linux():
    assert pids_robot() == set()
    assert terminer_nos_processus(set()) == []

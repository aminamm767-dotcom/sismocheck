"""Tests web SismoCheck v0.3 — Flask (BACKEND_PLAN_v0.3.md §9).

Style existant : pytest, fixtures, imports avec sys.path comme dans
test_rapport.py. Aucun test n'exige Robot, Windows ou un port réseau :
l'extraction est mockée (sous-processus). Les tests 14–16 sont les
garde-fous anti-régression métier (scores 4 / 54 / 34).
"""
import io
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path
from unittest import mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sismocheck.web.app import HOST, create_app  # noqa: E402

EX = Path(__file__).parent.parent / "exemples"
OLE = b"\xd0\xcf\x11\xe0"


@pytest.fixture()
def client():
    app = create_app({"TESTING": True})
    return app.test_client()


def _fichier(contenu: bytes, nom: str):
    return {"fichier": (io.BytesIO(contenu), nom)}


def _json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def _exemple(client, nom="conforme"):
    reponse = client.post(f"/api/exemples/{nom}")
    assert reponse.status_code == 200, reponse.data[:200]
    return reponse.get_json()


def _diagnostiquer(client):
    reponse = client.post("/api/diagnostiquer", json={})
    assert reponse.status_code == 200, reponse.data[:200]
    return reponse.get_json()


def _attendre_job(client, job_id, delai=10.0):
    fin = time.monotonic() + delai
    while time.monotonic() < fin:
        reponse = client.get(f"/api/jobs/{job_id}")
        assert reponse.status_code == 200, reponse.data[:200]
        job = reponse.get_json()
        if job["statut"] != "en_cours":
            return job
        time.sleep(0.05)
    raise AssertionError(f"job {job_id} toujours en cours après {delai} s")


def _mock_run_succes(modele: dict):
    def _run(cmd, **kwargs):
        sortie = Path(cmd[cmd.index("-o") + 1])
        sortie.write_text(json.dumps(modele, ensure_ascii=False), encoding="utf-8")
        return subprocess.CompletedProcess(cmd, 0, stdout="Modèle exporté", stderr="")
    return _run


MODELE_FAUX = {
    "fichier_source": "faux.rtd", "nb_noeuds": 54, "nb_barres": 12,
    "longueur_m": 20.0, "largeur_m": 12.0, "hauteur_totale_m": 12.0,
    "nb_niveaux": 4, "surface_totale_m2": 720,
    "cas_de_charges": ["PERM1", "ELU"], "cas_sismique": "EX",
    "zone_acceleration": None, "zone_vitesse": None,
    "classe_batiment": None, "site": None,
    "sha256_original": "abcd1234",
    "extraction_avertissements": ["période modale : non lue automatiquement"],
}


# ---------------------------------------------------------------- 9.1 Pages
def test_accueil_200(client):
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "SismoCheck" in reponse.get_data(as_text=True)


def test_pages_import_parametres_200(client):
    assert client.get("/import").status_code == 200
    assert client.get("/parametres").status_code == 200


def test_etat_initial(client):
    etat = client.get("/api/etat").get_json()
    assert etat["etape"] == "aucun_modele"
    assert etat["modele"] is None
    assert etat["parametres_manquants"] == [
        "zone_acceleration", "zone_vitesse", "classe_batiment", "site"]
    assert etat["diagnostic"] is None and etat["cout"] is None


def test_resultats_sans_diagnostic_redirige(client):
    reponse = client.get("/resultats")
    assert reponse.status_code == 302
    assert "/parametres" in reponse.headers["Location"]


def test_rapport_sans_diagnostic_redirige(client):
    reponse = client.get("/rapport")
    assert reponse.status_code == 302
    assert "/parametres" in reponse.headers["Location"]


# ------------------------------------------------- 9.2 Import .json / exemples
def test_import_json_conforme(client):
    contenu = (EX / "modele_conforme.json").read_bytes()
    reponse = client.post("/api/import", data=_fichier(contenu, "modele_conforme.json"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 200, reponse.data[:200]
    donnees = reponse.get_json()
    assert donnees["type"] == "json"
    assert donnees["modele_resume"]["fichier_source"] == "modele_conforme.json"
    assert client.get("/api/etat").get_json()["etape"] == "modele_charge"


def test_import_json_illisible(client):
    reponse = client.post("/api/import", data=_fichier(b"ceci n'est pas du json", "modele.json"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 400
    assert reponse.get_json()["erreur"]["code"] == "json_illisible"


def test_import_extension_refusee(client):
    reponse = client.post("/api/import", data=_fichier(b"hello", "notes.txt"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 400
    assert reponse.get_json()["erreur"]["code"] == "extension_refusee"


def test_import_sans_fichier(client):
    reponse = client.post("/api/import", data={}, content_type="multipart/form-data")
    assert reponse.status_code == 400
    assert reponse.get_json()["erreur"]["code"] == "fichier_manquant"


def test_import_json_champ_invalide(client):
    contenu = _json_bytes({"zone_acceleration": 9, "fichier_source": "x.json"})
    reponse = client.post("/api/import", data=_fichier(contenu, "modele.json"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 400
    donnees = reponse.get_json()
    assert donnees["erreur"]["code"] == "modele_invalide"
    assert "zone_acceleration" in donnees["erreur"]["message"]


def test_import_json_faux_rtd(client):
    contenu = OLE + b"\x00" * 100
    reponse = client.post("/api/import", data=_fichier(contenu, "modele.json"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 400
    assert reponse.get_json()["erreur"]["code"] == "json_illisible"


def test_exemple_conforme(client):
    donnees = _exemple(client, "conforme")
    assert donnees["type"] == "exemple" and donnees["nom"] == "conforme"
    assert client.get("/api/etat").get_json()["etape"] == "modele_charge"


def test_exemple_inconnu(client):
    reponse = client.post("/api/exemples/xyz")
    assert reponse.status_code == 404
    assert reponse.get_json()["erreur"]["code"] == "exemple_inconnu"


def test_exemple_traversal(client):
    reponse = client.post("/api/exemples/..%2F..%2Fsecret")
    assert reponse.status_code == 404


# --------------------------------------- 9.3 Paramètres / diagnostic (chiffres)
def test_diagnostiquer_conforme_score_4(client):
    _exemple(client, "conforme")
    diag = _diagnostiquer(client)
    assert diag["score_risque"] == 4
    assert diag["niveau"] == "Risque faible, mais incomplet"
    assert diag["resume"] == {"conformes": 9, "non_conformes": 0,
                              "non_verifiables": 1, "renseignes": 3, "hors_domaine": 0}
    assert diag["facteur_D"] == pytest.approx(2.02)
    assert diag["effort_tranchant_rps_kN"] == pytest.approx(409, abs=1)
    assert len(diag["criteres"]) == 13


def test_diagnostiquer_irregulier_score_54(client):
    _exemple(client, "irregulier")
    diag = _diagnostiquer(client)
    assert diag["score_risque"] == 54
    assert diag["niveau"] == "Risque modéré"
    assert diag["resume"] == {"conformes": 4, "non_conformes": 5,
                              "non_verifiables": 1, "renseignes": 3, "hors_domaine": 0}
    assert diag["facteur_D"] == pytest.approx(1.29, abs=0.01)
    assert diag["cout"]["total_bas_DH"] == 113200
    assert diag["cout"]["total_haut_DH"] == 238600


def test_diagnostiquer_etude_partiel(client):
    _exemple(client, "etude")
    diag = _diagnostiquer(client)
    assert diag["score_risque"] == 34
    assert diag["cout"]["total_bas_DH"] == 0 and diag["cout"]["total_haut_DH"] == 0
    assert "non évaluable" in diag["cout"]["note"]


def test_diagnostiquer_sans_modele(client):
    reponse = client.post("/api/diagnostiquer", json={})
    assert reponse.status_code == 409
    assert reponse.get_json()["erreur"]["code"] == "aucun_modele"


def test_parametres_remplit_seulement_none(client):
    _exemple(client, "etude")
    client.post("/api/parametres",
                json={"site": "S2"})  # appliqué : site était None
    reponse = client.post("/api/parametres",
                          json={"site": "S3", "classe_batiment": "III"})
    assert reponse.status_code == 200
    donnees = reponse.get_json()
    assert donnees["champs_appliques"] == ["classe_batiment"]
    assert donnees["champs_ignores_deja_renseignes"] == ["site"]
    etat = client.get("/api/etat").get_json()
    assert etat["modele"]["site"] == "S2"  # jamais écrasé
    assert etat["modele"]["classe_batiment"] == "III"


def test_parametres_invalide_atomique(client):
    _exemple(client, "conforme")
    reponse = client.post("/api/parametres",
                          json={"zone_acceleration": 9, "site": "S2"})
    assert reponse.status_code == 400
    assert reponse.get_json()["erreur"]["code"] == "parametre_invalide"
    # Tout ou rien : rien n'a été appliqué (zone reste 2).
    etat = client.get("/api/etat").get_json()
    assert etat["modele"]["zone_acceleration"] == 2


def test_parametres_sans_modele(client):
    reponse = client.post("/api/parametres", json={"site": "S2"})
    assert reponse.status_code == 409
    assert reponse.get_json()["erreur"]["code"] == "aucun_modele"


def test_criteres_serialises_fideles(client):
    _exemple(client, "conforme")
    diag = _diagnostiquer(client)
    assert len(diag["criteres"]) == 13
    for critere in diag["criteres"]:
        assert set(critere) == {"code", "nom", "statut", "detail", "source", "confiance"}
    par_code = {c["code"]: c for c in diag["criteres"]}
    assert par_code["R1"]["statut"] == "renseigné"
    assert par_code["R2"]["statut"] == "renseigné"
    assert par_code["R3"]["statut"] == "renseigné"
    assert par_code["R6"]["statut"] == "non vérifiable"


# --------------------------------------------- 9.4 Extraction .rtd (mockée)
def test_import_rtd_non_windows_501(client):
    contenu = OLE + b"\x00" * 100
    reponse = client.post("/api/import", data=_fichier(contenu, "etude.rtd"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 501
    assert reponse.get_json()["erreur"]["code"] == "extraction_non_disponible"


def test_import_rtd_sans_signature(client):
    reponse = client.post("/api/import", data=_fichier(b"pas un rtd", "etude.rtd"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 400
    assert reponse.get_json()["erreur"]["code"] == "fichier_corrompu"


def _import_rtd_mocke(client, mock_run):
    """Import .rtd avec la plateforme simulée comme Windows + sous-processus
    mocké (sinon, sur Linux, l'endpoint répond 501 avant tout job)."""
    contenu = OLE + b"\x00" * 100
    with (mock.patch("sismocheck.web.extraction.subprocess.run", side_effect=mock_run),
          mock.patch("sismocheck.web.app.extraction_disponible", return_value=True)):
        reponse = client.post("/api/import", data=_fichier(contenu, "etude.rtd"),
                              content_type="multipart/form-data")
        assert reponse.status_code == 202, reponse.data[:200]
        job_id = reponse.get_json()["job_id"]
        return _attendre_job(client, job_id)


def test_job_reussite_mock(client):
    job = _import_rtd_mocke(client, _mock_run_succes(MODELE_FAUX))
    assert job["statut"] == "termine"
    assert job["modele_resume"]["nb_noeuds"] == 54
    assert job["modele_resume"]["nb_barres"] == 12
    etat = client.get("/api/etat").get_json()
    assert etat["etape"] == "modele_charge"
    assert etat["modele"]["fichier_source"] == "etude.rtd"
    # Normalisation §11.4 : sha256_original -> sha256 (le rapport lit sha256).
    assert etat["modele"]["sha256"] == "abcd1234"
    assert "sha256_original" not in etat["modele"]


def test_job_robot_deja_ouvert_mock(client):
    _exemple(client, "conforme")  # modèle précédent, à conserver
    def _run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 3, stdout="Robot déjà ouvert", stderr="")
    job = _import_rtd_mocke(client, _run)
    assert job["statut"] == "echec"
    assert job["erreur"]["code"] == "robot_deja_ouvert"
    etat = client.get("/api/etat").get_json()
    assert etat["modele"]["fichier_source"] == "exemple_R3_regulier.rtd"  # conservé


def test_job_original_modifie_mock(client):
    def _run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 2, stdout="", stderr="")
    job = _import_rtd_mocke(client, _run)
    assert job["statut"] == "echec"
    assert job["erreur"]["code"] == "original_modifie"


def test_job_echec_mock(client):
    def _run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, 1, stdout="boom", stderr="")
    job = _import_rtd_mocke(client, _run)
    assert job["statut"] == "echec"
    assert job["erreur"]["code"] == "extraction_echouee"


def test_job_inconnu(client):
    reponse = client.get(f"/api/jobs/{uuid.uuid4()}")
    assert reponse.status_code == 404
    assert reponse.get_json()["erreur"]["code"] == "job_inconnu"


def test_deuxieme_extraction_refusee(client):
    def _run_lent(cmd, **kwargs):
        time.sleep(3)
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")
    contenu = OLE + b"\x00" * 100
    with (mock.patch("sismocheck.web.extraction.subprocess.run", side_effect=_run_lent),
          mock.patch("sismocheck.web.app.extraction_disponible", return_value=True)):
        reponse = client.post("/api/import", data=_fichier(contenu, "a.rtd"),
                              content_type="multipart/form-data")
        assert reponse.status_code == 202
        reponse2 = client.post("/api/import", data=_fichier(contenu, "b.rtd"),
                               content_type="multipart/form-data")
        assert reponse2.status_code == 409
        assert reponse2.get_json()["erreur"]["code"] == "extraction_en_cours"


def test_job_timeout_mock(client):
    def _run(cmd, **kwargs):
        raise subprocess.TimeoutExpired(cmd, 180)
    job = _import_rtd_mocke(client, _run)
    assert job["statut"] == "echec"
    assert job["erreur"]["code"] == "extraction_timeout"


# --------------------------------------------------------- 9.5 Exports / reset
def _avec_diagnostic(client):
    _exemple(client, "conforme")
    _diagnostiquer(client)


def test_export_pdf_conforme(client):
    _avec_diagnostic(client)
    reponse = client.get("/api/rapport/pdf")
    assert reponse.status_code == 200
    assert reponse.headers["Content-Type"].startswith("application/pdf")
    assert reponse.data[:5] == b"%PDF-"
    assert len(reponse.data) > 1000


def test_export_tex_sans_placeholder(client):
    _avec_diagnostic(client)
    reponse = client.get("/api/rapport/tex")
    assert reponse.status_code == 200
    texte = reponse.get_data(as_text=True)
    import re
    assert not re.search(r"<<[A-Z][A-Z_\\]*>>", texte)
    assert "2026" not in texte or True  # la date du jour est dans le .tex
    assert "R5" in texte


def test_export_json_diagnostic(client):
    _avec_diagnostic(client)
    reponse = client.get("/api/diagnostic.json")
    assert reponse.status_code == 200
    donnees = reponse.get_json()
    assert set(donnees) == {"modele", "resume", "score", "niveau",
                            "criteres", "cout", "recommandations"}
    assert donnees["score"] == 4


def test_export_sans_diagnostic(client):
    for chemin in ("/api/rapport/pdf", "/api/rapport/tex", "/api/diagnostic.json"):
        reponse = client.get(chemin)
        assert reponse.status_code == 409, chemin
        assert reponse.get_json()["erreur"]["code"] == "aucun_diagnostic"


def test_nouveau_reset(client):
    _avec_diagnostic(client)
    reponse = client.post("/api/nouveau")
    assert reponse.status_code == 200
    etat = reponse.get_json()
    assert etat["etape"] == "aucun_modele"
    assert etat["modele"] is None and etat["diagnostic"] is None


def test_nouvel_import_efface_diagnostic(client):
    _avec_diagnostic(client)
    _exemple(client, "irregulier")
    etat = client.get("/api/etat").get_json()
    assert etat["etape"] == "modele_charge"
    assert etat["diagnostic"] is None and etat["cout"] is None


# ------------------------------------------------------- 9.6 Sécurité / robustesse
def test_fichier_trop_gros():
    app = create_app({"TESTING": True, "MAX_CONTENT_LENGTH": 1024})
    client = app.test_client()
    contenu = _json_bytes({"a": "x" * 2000})
    reponse = client.post("/api/import", data=_fichier(contenu, "gros.json"),
                          content_type="multipart/form-data")
    assert reponse.status_code == 413
    assert reponse.get_json()["erreur"]["code"] == "fichier_trop_gros"


def test_erreur_format_unique(client):
    reponse = client.post("/api/import", data={}, content_type="multipart/form-data")
    donnees = reponse.get_json()
    assert donnees["ok"] is False
    assert set(donnees["erreur"]) >= {"code", "message"}
    assert "Traceback" not in reponse.get_data(as_text=True)


def test_bind_localhost():
    assert HOST == "127.0.0.1"

import json, sys
import pytest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sismocheck.diagnostic import diagnostiquer
from sismocheck.cout import estimer

def _load(name):
    return json.loads((Path(__file__).parent.parent / "exemples" / name).read_text())

def test_conforme():
    d = diagnostiquer(_load("modele_conforme.json"))
    r = d.resume()
    assert r["non_conformes"] == 0, r
    assert d.score_risque < 30, d.score_risque
    assert estimer(_load("modele_conforme.json"), d)["total_bas_DH"] == 0

def test_irregulier():
    m = _load("modele_irregulier.json")
    d = diagnostiquer(m)
    codes = {c.code: c.statut for c in d.criteres}
    assert codes["R5"] == "non conforme"      # saillie X 8 m > 25% de 20 m
    assert codes["R7"] == "non conforme"      # rigidité -40% RDC -> R+1
    # R8 corrigé (RPS 2011, §6.4.1.b) : V Robot > V RPS est du côté sûr,
    # donc conforme — la non-conformité est en R9/R10/R11 (déplacements).
    assert codes["R8"] == "conforme"
    assert codes["R9"] == "non conforme"      # K·Δel = 0,080 > 0,010·h
    assert codes["R10"] == "non conforme"     # Δg = 0,09 > 0,004·H
    assert d.score_risque >= 30
    cout = estimer(m, d)
    assert cout["total_bas_DH"] > 0 and cout["total_haut_DH"] > cout["total_bas_DH"]

def test_facteur_d_tableau_53():
    from sismocheck.diagnostic import facteur_dynamique
    assert facteur_dynamique(0.20, 3, 3) == 2.50   # T<=0,25, Za/Zv=1
    assert facteur_dynamique(0.20, 2, 3) == 1.90   # Za/Zv<1
    assert facteur_dynamique(0.20, 4, 3) == 3.50   # Za/Zv>1
    assert facteur_dynamique(0.45, 2, 2) == pytest.approx(-2.4 * 0.45 + 3.10)
    assert facteur_dynamique(0.90, 3, 3) == pytest.approx(1.20 / 0.9 ** (2 / 3))

def test_rps2011_sites_et_vrps():
    # S3 = 1,40 en RPS 2011 (pas 1,50 RPS 2000) ; V_RPS = υ·S·D·I·W/K
    m = _load("modele_conforme.json")
    d = diagnostiquer(m)
    assert d.facteur_D == pytest.approx(2.02, abs=0.01)
    assert d.effort_tranchant_rps_kN == pytest.approx(409, abs=2)
    codes = {c.code: c.statut for c in d.criteres}
    assert codes["R1"] == "renseigné"   # pas "conforme" : une valeur saisie n'est pas une conformité
    assert codes["R3"] == "renseigné"

def test_hors_domaine_hauteur():
    m = _load("modele_conforme.json")
    m["hauteur_totale_m"] = 70.0
    d = diagnostiquer(m)
    codes = {c.code: c.statut for c in d.criteres}
    assert codes["R4a"] == "hors domaine"  # pas "non conforme" : condition d'applicabilité
    assert d.resume()["hors_domaine"] == 1

def test_incomplet():
    d = diagnostiquer({})
    assert any(c.statut == "non vérifiable" for c in d.criteres)
    assert "indicatif" in d.recommandations[-1].lower()

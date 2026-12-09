import json, sys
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
    assert codes["R8"] == "non conforme"      # V Robot / V RPS = 1,5
    assert d.score_risque >= 30
    cout = estimer(m, d)
    assert cout["total_bas_DH"] > 0 and cout["total_haut_DH"] > cout["total_bas_DH"]

def test_incomplet():
    d = diagnostiquer({})
    assert any(c.statut == "non vérifiable" for c in d.criteres)
    assert "indicatif" in d.recommandations[-1].lower()

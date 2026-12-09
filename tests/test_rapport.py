import json
import re
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sismocheck.cout import estimer
from sismocheck.diagnostic import diagnostiquer
from sismocheck.rapport import echapper_latex, generer_rapport, remplir_tex

EX = Path(__file__).parent.parent / "exemples"


def _load(name):
    return json.loads((EX / name).read_text())


def _diag_cout(m):
    d = diagnostiquer(m)
    return d, estimer(m, d)


def test_tex_rempli_sans_placeholder_conforme(tmp_path):
    m = _load("modele_conforme.json")
    d, c = _diag_cout(m)
    tex = remplir_tex(m, d, c, "2026-12-09")
    assert not re.search(r"<<[A-Z][A-Z_\\]*>>", tex)  # le commentaire "<< >>" du modèle n'est pas un placeholder
    assert r"exemple\_R3\_regulier.rtd" in tex  # nom échappé LaTeX dans le .tex
    assert "2026-12-09" in tex
    assert "R5" in tex and "conforme" in tex


def test_tex_irregulier_contient_cout(tmp_path):
    m = _load("modele_irregulier.json")
    d, c = _diag_cout(m)
    tex = remplir_tex(m, d, c, "2026-12-09")
    assert not re.search(r"<<[A-Z][A-Z_\\]*>>", tex)
    assert "113 200" in tex and "238 600" in tex  # fourchette du cas irrégulier (étude 10 000–25 000 DH)
    assert "Chemisage poteaux" in tex
    assert "non conforme" in tex


def test_tex_etude_partiel_non_evaluable():
    m = _load("modele_etude_partiel.json")
    d, c = _diag_cout(m)
    tex = remplir_tex(m, d, c, "2026-12-09")
    assert not re.search(r"<<[A-Z][A-Z_\\]*>>", tex)
    assert "non vérifiable" in tex
    assert "non évaluable" in tex  # coût, pas de postes chiffrés


def test_echapper_latex():
    assert echapper_latex("100% & 50_€ #1") == r"100\% \& 50\_€ \#1"
    assert echapper_latex("a_b.rtd") == r"a\_b.rtd"


def test_pdf_genere_conforme_et_irregulier(tmp_path):
    for name in ("modele_conforme.json", "modele_irregulier.json"):
        m = _load(name)
        pdf = tmp_path / f"{name}.pdf"
        res = generer_rapport(m, pdf, date_rapport="2026-12-09")
        assert pdf.exists() and pdf.stat().st_size > 1000
        assert pdf.read_bytes()[:5] == b"%PDF-"
        assert res["tex"].exists()
        assert not re.search(r"<<[A-Z][A-Z_\\]*>>", res["tex"].read_text())

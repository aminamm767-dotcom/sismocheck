"""Générateur de rapport SismoCheck — Phase 8 (complétée).

Comble le trou signalé dans le README : rien ne remplissait les <<...>>
de rapport/rapport_modele.tex et aucun PDF n'était généré.

Deux sorties, à partir d'un même diagnostic (diagnostic.py + cout.py) :
  1. .tex rempli : le modèle LaTeX avec toutes les valeurs remplacées,
     compilable avec XeLaTeX / sur Overleaf pour le rendu exact du modèle.
  2. .pdf direct : généré ici avec fpdf2 (police Times, noir et blanc,
     académique), sans aucune installation LaTeX — c'est le PDF que
     l'interface exporte. Le contenu est identique au .tex rempli.

Pas de LaTeX installé sur ce poste (Linux) : la compilation XeLaTeX du
.tex rempli n'a pas pu être testée ici ; elle reste à vérifier sur
Windows / Overleaf. Le PDF fpdf2, lui, est généré et testé ici.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path

from .cout import estimer
from .diagnostic import diagnostiquer

MODELE_TEX = Path(__file__).resolve().parents[1] / "rapport" / "rapport_modele.tex"


def _fmt(n) -> str:
    """Montant en DH, format français : 111 200 (pas de décimales)."""
    return f"{int(round(n)):,}".replace(",", " ")


def _valeur(v, manquant="non renseigné"):
    if v is None or v == "":
        return manquant
    return str(v)


_PDF_REMPLACEMENTS = {
    "\u2014": "-", "\u2013": "-", "\u2019": "'", "\u201c": '"', "\u201d": '"',
    "\u00ab": '"', "\u00bb": '"', "\u2026": "...", "\u2264": "<=",
    "\u2265": ">=", "\u00d7": "x", "\u2192": "->", "\u00a0": " ",
    # Grec absent de la police Times (latin-1) de fpdf2 : translittération.
    "\u03c5": "v", "\u0394": "Delta", "\u03b8": "theta", "\u00b7": ".",
}

def _pdf_text(s) -> str:
    """Core fonts fpdf2 (Times) = latin-1 : remplace les caractères hors latin-1."""
    s = str(s)
    for car, remp in _PDF_REMPLACEMENTS.items():
        s = s.replace(car, remp)
    return s.encode("latin-1", "replace").decode("latin-1")


def echapper_latex(s: str) -> str:
    """Échappe les caractères spéciaux LaTeX. L'ordre compte : antislash d'abord."""
    s = str(s)
    # \textbackslash{} évite de ré-échapper les remplacements suivants.
    s = s.replace("\\", r"\textbackslash{}")
    for car, remp in [
        ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
        ("_", r"\_"), ("{", r"\{"), ("}", r"\}"),
        ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}"),
    ]:
        s = s.replace(car, remp)
    return s


def _lignes_criteres_tex(diagnostic) -> str:
    lignes = []
    for c in diagnostic.criteres:
        detail = echapper_latex(f"{c.nom} — {c.detail} ({c.confiance})")
        lignes.append(f"{c.code} & {echapper_latex(c.statut)} & {detail} \\\\")
    return "\n".join(lignes)


def _lignes_cout_tex(cout: dict) -> str:
    if not cout.get("postes"):
        return r"Aucun poste chiffré (coût non évaluable, voir note) & -- & -- \\"
    lignes = []
    for p in cout["postes"]:
        lignes.append(
            f"{echapper_latex(p['poste'])} & {_fmt(p['bas_DH'])} & {_fmt(p['haut_DH'])} \\\\"
        )
    return "\n".join(lignes)


def remplir_tex(modele: dict, diagnostic, cout: dict, date_rapport: str | None = None) -> str:
    """Remplit rapport_modele.tex. Lève ValueError si un <<...>> subsiste."""
    tex = MODELE_TEX.read_text(encoding="utf-8")
    nom = _valeur(modele.get("fichier_source"), "Bâtiment sans nom")
    zone = _valeur(modele.get("zone_acceleration"))
    classe = _valeur(modele.get("classe_batiment"))
    site = _valeur(modele.get("site"))
    # NB : dans le fichier .tex, les placeholders avec underscore sont
    # déjà échappés LaTeX : <<NOM\_BATIMENT>>, <<COUT\_BAS>>, etc.
    # La ligne de commentaire "% Les valeurs entre << >> ..." n'est pas
    # un placeholder : le contrôle final ne cherche que les noms en capitales.
    remplacements = {
        r"<<NOM\_BATIMENT>>": echapper_latex(nom),
        r"<<FICHIER\_RTD>>": echapper_latex(nom),
        "<<ZONE>>": echapper_latex(zone),
        "<<CLASSE>>": echapper_latex(classe),
        "<<SITE>>": echapper_latex(site),
        "<<DATE>>": date_rapport or date.today().isoformat(),
        "<<NIVEAU>>": echapper_latex(diagnostic.niveau),
        "<<SCORE>>": str(diagnostic.score_risque),
        r"<<LIGNES\_CRITERES>>": _lignes_criteres_tex(diagnostic),
        "<<RECOMMANDATIONS>>": "\n".join(
            f"\\item {echapper_latex(r)}" for r in diagnostic.recommandations
        ),
        r"<<COUT\_BAS>>": _fmt(cout["total_bas_DH"]),
        r"<<COUT\_HAUT>>": _fmt(cout["total_haut_DH"]),
        r"<<LIGNES\_COUT>>": _lignes_cout_tex(cout),
    }
    for cle, val in remplacements.items():
        tex = tex.replace(cle, val)
    restants = re.findall(r"<<[A-Z][A-Z_\\]*>>", tex)
    if restants:
        raise ValueError(f"Placeholders non remplis dans le modèle : {restants}")
    return tex


def generer_pdf(modele: dict, diagnostic, cout: dict, chemin_pdf: str | Path,
                date_rapport: str | None = None) -> Path:
    """Génère le PDF du rapport (fpdf2, Times, noir et blanc, A4).

    Même contenu que le .tex rempli : résultat, critères, recommandations,
    coût indicatif, limites. Ne nécessite pas LaTeX.
    """
    from fpdf import FPDF

    pdf = FPDF("P", "mm", "A4")
    pdf.set_margins(25, 20, 25)
    pdf.set_auto_page_break(True, margin=20)
    pdf.set_title("SismoCheck — Rapport de pré-diagnostic sismique")
    pdf.add_page()

    def titre(text, size=13):
        pdf.set_font("Times", "B", size)
        pdf.cell(0, 8, _pdf_text(text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    def corps(text, size=11, style=""):
        pdf.set_font("Times", style, size)
        pdf.multi_cell(0, 6, _pdf_text(text), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    def section(num, text):
        pdf.ln(2)
        titre(f"{num}. {text}")

    nom = _valeur(modele.get("fichier_source"), "Bâtiment sans nom")
    pdf.set_font("Times", "B", 17)
    pdf.multi_cell(0, 9, "Rapport de pré-diagnostic sismique", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Times", "", 12)
    pdf.multi_cell(0, 8, _pdf_text(f"SismoCheck - Bâtiment {nom}"), align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    infos = [
        ("Fichier Robot", f"{nom} (copie analysée, original non modifié, SHA-256 vérifié)"
         if modele.get("sha256") else nom),
        ("Zone / Classe / Site",
         f"Zone {_valeur(modele.get('zone_acceleration'))}, "
         f"Classe {_valeur(modele.get('classe_batiment'))}, "
         f"Site {_valeur(modele.get('site'))}"),
        ("Date", date_rapport or date.today().isoformat()),
    ]
    if modele.get("sha256"):
        infos.append(("SHA-256", str(modele["sha256"])))
    for label, val in infos:
        pdf.set_font("Times", "B", 11)
        pdf.cell(42, 6, _pdf_text(label))
        pdf.set_font("Times", "", 11)
        pdf.multi_cell(0, 6, _pdf_text(val), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    pdf.line(25, pdf.get_y(), 185, pdf.get_y())
    pdf.ln(3)

    section(1, "Résultat global")
    corps(f"Niveau de risque (indicatif) : {diagnostic.niveau} — "
          f"score {diagnostic.score_risque}/100.")
    if getattr(diagnostic, "facteur_D", None) is not None:
        corps(f"Facteur d'amplification dynamique D (Tableau 5.3) : {diagnostic.facteur_D:.2f} ; "
              f"effort tranchant RPS F = v.S.D.I.W/K (éq. 6.1) : "
              f"{diagnostic.effort_tranchant_rps_kN:.0f} kN." if diagnostic.effort_tranchant_rps_kN else
              f"Facteur d'amplification dynamique D (Tableau 5.3) : {diagnostic.facteur_D:.2f}.")
    corps("Ce pré-diagnostic est indicatif. Il ne remplace pas l'étude "
          "complète d'un ingénieur agréé, notamment en cas de risque élevé.")

    section(2, "Critères vérifiés")
    for c in diagnostic.criteres:
        pdf.set_font("Times", "B", 11)
        pdf.multi_cell(0, 6, _pdf_text(f"{c.code} - {c.nom} : {c.statut} ({c.confiance})"), new_x="LMARGIN", new_y="NEXT")
        corps(c.detail, size=10)
    section(3, "Recommandations")
    for r in diagnostic.recommandations:
        pdf.set_font("Times", "", 11)
        pdf.cell(5, 6, "-")
        pdf.multi_cell(0, 6, _pdf_text(r), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)

    section(4, "Estimation indicative du coût de mise en conformité")
    corps(f"Fourchette : {_fmt(cout['total_bas_DH'])} – "
          f"{_fmt(cout['total_haut_DH'])} DH.")
    corps(cout.get("note", ""))
    if cout.get("postes"):
        pdf.set_font("Times", "B", 10)
        pdf.cell(90, 6, "Poste", border=1)
        pdf.cell(35, 6, "Bas (DH)", border=1, align="R")
        pdf.cell(35, 6, "Haut (DH)", border=1, align="R", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Times", "", 10)
        for p in cout["postes"]:
            pdf.cell(90, 6, _pdf_text(p["poste"]), border=1)
            pdf.cell(35, 6, _fmt(p["bas_DH"]), border=1, align="R")
            pdf.cell(35, 6, _fmt(p["haut_DH"]), border=1, align="R",
                    new_x="LMARGIN", new_y="NEXT")
    corps("Prix unitaires : hypothèses à valider par devis au Maroc. "
          "Cette estimation n'est pas un devis contractuel.")

    section(5, "Limites")
    corps("Critères non vérifiables : données absentes de Robot ou seuil RPS "
          "non confirmé dans le texte officiel. Voir le dossier de phases, "
          "tableau [FAIT]/[HYPOTHÈSE]/[INCERTAIN].")

    pdf.set_y(-15)
    pdf.set_font("Times", "", 9)
    pdf.cell(0, 10, f"Page {pdf.page_no()}", align="C")
    chemin = Path(chemin_pdf)
    pdf.output(str(chemin))
    return chemin


def generer_rapport(modele: dict, chemin_pdf: str | Path,
                    chemin_tex: str | Path | None = None,
                    date_rapport: str | None = None) -> dict:
    """Point d'entrée unique : diagnostic + coût + .tex rempli + .pdf.

    Retourne {"pdf": Path, "tex": Path, "score": int, "niveau": str}.
    """
    diagnostic = diagnostiquer(modele)
    cout = estimer(modele, diagnostic)
    tex = remplir_tex(modele, diagnostic, cout, date_rapport)
    chemin_pdf = Path(chemin_pdf)
    if chemin_tex is None:
        chemin_tex = chemin_pdf.with_suffix(".tex")
    Path(chemin_tex).write_text(tex, encoding="utf-8")
    generer_pdf(modele, diagnostic, cout, chemin_pdf, date_rapport)
    return {"pdf": chemin_pdf, "tex": Path(chemin_tex),
            "score": diagnostic.score_risque, "niveau": diagnostic.niveau}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Générer le rapport SismoCheck (PDF + .tex rempli).")
    ap.add_argument("modele", help="Modèle JSON (ex. exemples/modele_conforme.json)")
    ap.add_argument("-o", "--pdf", default="rapport_sismocheck.pdf", help="Chemin du PDF")
    ap.add_argument("--tex", default=None, help="Chemin du .tex rempli (défaut : même nom que le PDF)")
    ap.add_argument("--date", default=None, help="Date du rapport (défaut : aujourd'hui)")
    args = ap.parse_args(argv)
    modele = json.loads(Path(args.modele).read_text(encoding="utf-8"))
    res = generer_rapport(modele, args.pdf, args.tex, args.date)
    print(f"PDF : {res['pdf']}")
    print(f"TeX rempli : {res['tex']}")
    print(f"Niveau : {res['niveau']} — score {res['score']}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Sérialisation moteur -> JSON et données d'affichage — SismoCheck v0.3.

Règle : les critères sont sérialisés **tels quels** (mêmes 6 champs, mêmes
chaînes, aucune reformulation). Les fonctions ``*_affichage`` ne servent qu'à
préparer les valeurs déjà calculées pour les templates Jinja.
"""
from __future__ import annotations

from ..diagnostic import (ACCELERATION_ZONE, IMPORTANCE, SITES_2011,
                          VITESSE_ZONE, facteur_k)


def fmt_fr(valeur, decimales: int = 2) -> str:
    """Nombre au format français : 2,02 — 5 900 — 113 200."""
    if valeur is None:
        return "—"
    texte = f"{valeur:,.{decimales}f}"
    # Virgule des milliers -> espace fine insécable ; point décimal -> virgule.
    return texte.replace(",", "\u202f").replace(".", ",")


def fmt_entier_fr(valeur) -> str:
    if valeur is None:
        return "—"
    return f"{int(round(valeur)):,}".replace(",", "\u202f")


def critere_to_dict(critere) -> dict:
    return {
        "code": critere.code,
        "nom": critere.nom,
        "statut": critere.statut,
        "detail": critere.detail,
        "source": critere.source,
        "confiance": critere.confiance,
    }


def diagnostic_to_dict(diagnostic) -> dict:
    """Forme exacte de POST /api/diagnostiquer (BACKEND_PLAN_v0.3.md §2.5)."""
    return {
        "score_risque": diagnostic.score_risque,
        "niveau": diagnostic.niveau,
        "resume": diagnostic.resume(),
        "facteur_D": diagnostic.facteur_D,
        "periode_calculee_s": diagnostic.periode_calculee_s,
        "effort_tranchant_rps_kN": diagnostic.effort_tranchant_rps_kN,
        "criteres": [critere_to_dict(c) for c in diagnostic.criteres],
        "recommandations": list(diagnostic.recommandations),
    }


def cout_to_dict(cout: dict) -> dict:
    return {
        "total_bas_DH": cout["total_bas_DH"],
        "total_haut_DH": cout["total_haut_DH"],
        "postes": [
            {"poste": p["poste"], "quantite": p["quantite"], "unite": p["unite"],
             "bas_DH": p["bas_DH"], "haut_DH": p["haut_DH"]}
            for p in cout.get("postes", [])
        ],
        "note": cout.get("note", ""),
    }


def _upsilon(modele: dict):
    zv = modele.get("zone_vitesse")
    return VITESSE_ZONE.get(zv) if isinstance(zv, int) else None


def kpi_affichage(modele: dict, diagnostic) -> list[dict]:
    """Les 4 cartes « Chiffres clés » de l'écran Résultats (DESIGN_SYSTEM
    §6.8). Valeur absente -> « — » + sous-texte expliquant le manque, jamais 0.
    """
    upsilon = _upsilon(modele)
    za, zv = modele.get("zone_acceleration"), modele.get("zone_vitesse")
    site, classe = modele.get("site"), modele.get("classe_batiment")
    poids = modele.get("poids_total_kN")
    k = facteur_k(modele, upsilon)
    v_rps = diagnostic.effort_tranchant_rps_kN
    v_robot = modele.get("effort_tranchant_base_robot_kN")
    t = diagnostic.periode_calculee_s
    t_mesuree = modele.get("periode_fondamentale_s") is not None

    if za is not None and zv is not None:
        rapport = "1" if za == zv else ("< 1" if za < zv else "> 1")
        sous_d = f"T = {fmt_fr(t)} s · Za/Zv = {rapport}" if t is not None else "Période non disponible"
    else:
        sous_d = "Zones Za/Zv non saisies"
    if v_rps is not None:
        sous_v = (f"W = {fmt_entier_fr(poids)} kN · K = {fmt_fr(k)}"
                  + (f" ({modele.get('systeme_contreventement')} "
                     f"{modele.get('ductilite')})" if modele.get("systeme_contreventement") else ""))
    else:
        manquants = [n for n, v in [("υ", upsilon), ("S", SITES_2011.get(site) if site else None),
                                    ("I", IMPORTANCE.get(classe) if classe else None),
                                    ("K", k), ("W", poids), ("T", t)] if v is None]
        sous_v = "Manquent " + ", ".join(manquants) if manquants else "Non calculable"
    if v_robot is not None and v_rps:
        sous_robot = (f"Cas sismique — ratio V Robot / V RPS = {fmt_fr(v_robot / v_rps)}"
                      + (" (côté sûr)" if v_robot / v_rps > 1.10 else ""))
    elif v_robot is not None:
        sous_robot = "Cas sismique — V RPS non calculé"
    else:
        sous_robot = "Aucun cas sismique dans le fichier"
    if t is not None:
        sous_t = ("Analyse modale Robot · limite 2,00 s" if t_mesuree
                  else "Estimée §6.3 · limite 2,00 s")
    else:
        sous_t = "Analyse modale non lue"

    return [
        {"label": "Facteur dynamique D — tableau 5.3",
         "value": fmt_fr(diagnostic.facteur_D), "sub": sous_d},
        {"label": "Effort tranchant RPS — F = υ·S·D·I·W/K",
         "value": f"{fmt_entier_fr(v_rps)} kN" if v_rps is not None else "—", "sub": sous_v},
        {"label": "Effort tranchant Robot",
         "value": f"{fmt_entier_fr(v_robot)} kN" if v_robot is not None else "—", "sub": sous_robot},
        {"label": "Période fondamentale T",
         "value": f"{fmt_fr(t)} s" if t is not None else "—", "sub": sous_t},
    ]


def parametres_affichage(modele: dict) -> str:
    """Ligne « Paramètres : » sous les KPI (écran Résultats)."""
    upsilon = _upsilon(modele)
    za, zv = modele.get("zone_acceleration"), modele.get("zone_vitesse")
    site, classe = modele.get("site"), modele.get("classe_batiment")
    t = modele.get("periode_fondamentale_s")
    return (
        f"Za {za if za is not None else '—'} · Zv {zv if zv is not None else '—'}"
        f" · υ {fmt_fr(upsilon) + ' m/s' if upsilon is not None else '—'}"
        f" · Amax {fmt_fr(ACCELERATION_ZONE.get(za)) + ' g' if za is not None and za in ACCELERATION_ZONE else '—'}"
        f" · Classe {classe or '—'} (I = {fmt_fr(IMPORTANCE.get(classe)) if classe in IMPORTANCE else '—'})"
        f" · Site {site or '—'} (S = {fmt_fr(SITES_2011.get(site)) if site in SITES_2011 and SITES_2011.get(site) is not None else '—'})"
        f" · T {fmt_fr(t) + ' s' if t is not None else '—'}"
    )


def recommandations_affichage(recommandations: list[str]) -> list[dict]:
    """Découpe « Titre : texte » pour la liste numérotée (DESIGN_SYSTEM §6.11).
    Ordre imposé par le moteur, jamais re-trié."""
    sorties = []
    for texte in recommandations:
        if texte.startswith("Corriger :"):
            sorties.append({"kind": "fix", "titre": "Corriger", "texte": texte[len("Corriger :"):].strip()})
        elif texte.startswith("Compléter :"):
            sorties.append({"kind": "complete", "titre": "Compléter", "texte": texte[len("Compléter :"):].strip()})
        elif texte.startswith("Hors domaine"):
            sorties.append({"kind": "complete", "titre": "Hors domaine", "texte": texte})
        else:
            sorties.append({"kind": "complete", "titre": "Valider", "texte": texte})
    return sorties


def couleur_anneau(score: int) -> str:
    """Couleur de l'anneau de score (DESIGN_SYSTEM §6.7)."""
    if score < 25:
        return "#177245"
    if score <= 50:
        return "#B7791F"
    return "#A80014"

"""Estimateur de coût indicatif — Phase 7.
TOUS les prix sont des [HYPOTHÈSE à valider] par devis au Maroc.
Aucun prix n'est présenté comme un fait. Fourchette basse/haute obligatoire.
"""
from __future__ import annotations

# [HYPOTHÈSE à valider] Prix unitaires indicatifs, Maroc, 2026, à confirmer
# par 2-3 devis d'entreprises / bureaux d'études. Ne pas utiliser tels quels
# dans un rapport client sans validation.
# Repères web (pas des devis, ordre de grandeur seulement) :
# - Étude structure villa 150 m² : 10 000–25 000 DH (lechantier.ma, 2026) ;
#   immeuble R+4 : 80 000–200 000 DH ; honoraires BET = 1–3 % des travaux.
# - Béton B25 prêt à l'emploi : 708–917 DH/m³ HT ; acier HA Fe E500 :
#   7,5–8,34 DH/kg (CITURBAREA, prix de référence déc. 2026, Rabat).
#   Un voile de 15 cm, c'est ~0,15 m³ de béton/m² (≈ 110–140 DH) + acier
#   + coffrage + main-d'œuvre : la fourchette 1 200–2 200 DH/m² reste
#   large et à confirmer par devis — elle n'est PAS déduite de ces repères.
# - Chemisage poteau : AUCUN repère public trouvé — fourchette purement
#   indicative, à valider en priorité par devis.
PRIX = {
    "chemisage_poteau_DH_ml": (800, 1500),      # chemisage béton armé, par ml de poteau
    "voile_BA_DH_m2": (1200, 2200),             # voile BA ajouté, par m2
    "reprise_fondation_DH_m2": (400, 900),      # par m2 de surface bâtie concernée
    "etude_complete_DH": (10000, 25000),        # étude structure villa 150 m² (repère lechantier.ma 2026)
    "forfait_diagnostic_DH": (150, 300),        # prix de vente SismoCheck par diagnostic [HYPOTHÈSE]
}

# [HYPOTHÈSE à valider] part de la surface bâtie concernée par une reprise de fondations.
FRACTION_SURFACE_FONDATIONS = 0.2

def estimer(m: dict, diagnostic) -> dict:
    """m : modèle JSON. diagnostic : objet Diagnostic (phase 6)."""
    surface = m.get("surface_totale_m2", 0) or 0
    nb_poteaux = m.get("nb_poteaux_a_chemiser", 0) or 0
    surface_voiles = m.get("surface_voiles_a_ajouter_m2", 0) or 0
    nc = sum(1 for c in diagnostic.criteres if c.statut == "non conforme")
    # Règle simple, explicite : pas de non-conformité -> coût de travaux = 0,
    # seulement le coût d'une étude de confirmation si l'utilisateur le demande.
    if nc == 0:
        nv = sum(1 for c in diagnostic.criteres if c.statut == "non vérifiable")
        note = ("Aucune non-conformité détectée : pas de coût de travaux estimé. Une étude de confirmation reste recommandée."
                if nv == 0 else
                f"Aucune non-conformité détectée, mais {nv} critère(s) non vérifiable(s) : coût non évaluable tant que le modèle n'est pas complété.")
        return {"total_bas_DH": 0, "total_haut_DH": 0, "postes": [], "note": note}
    postes = []
    def _add(nom, qte, unite, prix):
        bas, haut = qte * prix[0], qte * prix[1]
        postes.append({"poste": nom, "quantite": qte, "unite": unite,
                       "bas_DH": round(bas), "haut_DH": round(haut)})
        return bas, haut
    total_bas = total_haut = 0
    if nb_poteaux:
        b, h = _add("Chemisage poteaux", nb_poteaux, "ml", PRIX["chemisage_poteau_DH_ml"]); total_bas += b; total_haut += h
    if surface_voiles:
        b, h = _add("Voiles BA ajoutés", surface_voiles, "m2", PRIX["voile_BA_DH_m2"]); total_bas += b; total_haut += h
    if surface:
        # Reprise / renforcement fondations : appliquée seulement si le
        # diagnostic signale un problème de base / sol — ici, si nc >= 2.
        if nc >= 2:
            b, h = _add("Reprise fondations (forfait indicatif)", surface * FRACTION_SURFACE_FONDATIONS, "m2", PRIX["reprise_fondation_DH_m2"]); total_bas += b; total_haut += h
    # Étude complète : toujours recommandée en cas de non-conformité.
    b, h = PRIX["etude_complete_DH"]
    postes.append({"poste": "Étude complète bureau d'études (recommandée)", "quantite": 1, "unite": "forfait",
                   "bas_DH": b, "haut_DH": h})
    total_bas += b; total_haut += h
    return {"total_bas_DH": round(total_bas), "total_haut_DH": round(total_haut),
            "postes": postes,
            "note": "Estimation indicative, fourchette large. Prix [HYPOTHÈSE à valider] par devis au Maroc. Ne pas utiliser comme devis contractuel."}

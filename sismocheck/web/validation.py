"""Validation des entrées web — SismoCheck v0.3.

Règles (BACKEND_PLAN_v0.3.md §6.2) :
- ``null`` est toujours accepté (c'est « non renseigné »).
- Les chaînes numériques ("2") sont rejetées : pas de conversion silencieuse.
- Les booléens sont rejetés là où un int est attendu (``type(x) is int``,
  car ``isinstance(True, int)`` est vrai en Python).
- Les champs inconnus d'un modèle JSON sont tolérés ; ceux de
  POST /api/parametres sont ignorés silencieusement.
"""
from __future__ import annotations

CLASSES = ("I", "II", "III")
SITES = ("S1", "S2", "S3", "S4", "S5")
SYSTEMES = ("portiques", "portiques_voiles", "voiles", "voiles_couples")
DUCTILITES = ("ND1", "ND2", "ND3")

# Champs acceptés par POST /api/parametres (BACKEND_PLAN_v0.3.md §2.5).
# Valeur : (fonction de validation, description attendue pour le message).
PARAMETRES_ACCEPTES = {
    "zone_acceleration": (lambda v: type(v) is int and 0 <= v <= 4, "entier 0–4"),
    "zone_vitesse": (lambda v: type(v) is int and 0 <= v <= 4, "entier 0–4"),
    "classe_batiment": (lambda v: isinstance(v, str) and v in CLASSES, "I, II ou III"),
    "site": (lambda v: isinstance(v, str) and v in SITES, "S1 à S5"),
    "periode_fondamentale_s": (lambda v: _est_nombre(v) and 0 < v <= 10, "nombre > 0 et ≤ 10 s"),
    "systeme_contreventement": (lambda v: isinstance(v, str) and v in SYSTEMES,
                                "portiques, portiques_voiles, voiles ou voiles_couples"),
    "ductilite": (lambda v: isinstance(v, str) and v in DUCTILITES, "ND1, ND2 ou ND3"),
    "saillie_x_m": (lambda v: _est_nombre(v) and v >= 0, "nombre ≥ 0 m"),
    "saillie_y_m": (lambda v: _est_nombre(v) and v >= 0, "nombre ≥ 0 m"),
    "nb_poteaux_a_chemiser": (lambda v: type(v) is int and v >= 0, "entier ≥ 0"),
    "surface_voiles_a_ajouter_m2": (lambda v: _est_nombre(v) and v >= 0, "nombre ≥ 0 m²"),
}

# Champs d'un modèle JSON validés à l'import (mêmes règles que ci-dessus,
# plus les champs géométriques ; les autres clés sont tolérées).
CHAMPS_MODELE = dict(PARAMETRES_ACCEPTES)
CHAMPS_MODELE.update({
    "hauteur_totale_m": (lambda v: _est_nombre(v) and v > 0, "nombre > 0 m"),
    "longueur_m": (lambda v: _est_nombre(v) and v > 0, "nombre > 0 m"),
    "largeur_m": (lambda v: _est_nombre(v) and v > 0, "nombre > 0 m"),
    "poids_total_kN": (lambda v: _est_nombre(v) and v > 0, "nombre > 0 kN"),
    "surface_totale_m2": (lambda v: _est_nombre(v) and v > 0, "nombre > 0 m²"),
    "hauteur_etage_m": (lambda v: _est_nombre(v) and v > 0, "nombre > 0 m"),
    "effort_tranchant_base_robot_kN": (lambda v: _est_nombre(v) and v >= 0, "nombre ≥ 0 kN"),
    "effort_tranchant_base_rps_kN": (lambda v: _est_nombre(v) and v >= 0, "nombre ≥ 0 kN"),
    "deplacement_inter_etage_max_m": (lambda v: _est_nombre(v) and v >= 0, "nombre ≥ 0 m"),
    "deplacement_global_max_m": (lambda v: _est_nombre(v) and v >= 0, "nombre ≥ 0 m"),
})


def _est_nombre(v) -> bool:
    """int ou float, mais jamais bool."""
    return type(v) in (int, float)


def valider_parametres(donnees: dict) -> tuple[dict, list[dict]]:
    """Valide un corps POST /api/parametres.

    Retourne (valeurs_valides, erreurs). ``valeurs_valides`` ne contient que
    les champs connus et non-None. Les champs inconnus sont ignorés
    silencieusement. Atomicité : l'appelant ne doit rien appliquer si
    ``erreurs`` n'est pas vide (tout ou rien).
    """
    valides, erreurs = {}, []
    for champ, valeur in donnees.items():
        spec = PARAMETRES_ACCEPTES.get(champ)
        if spec is None:
            continue  # champ inconnu : ignoré silencieusement
        valide, attendu = spec
        if valeur is None:
            continue  # None = « ne pas modifier » ici
        if not valide(valeur):
            erreurs.append({"champ": champ, "valeur": valeur, "attendu": attendu})
        else:
            valides[champ] = valeur
    return valides, erreurs


def valider_modele(modele: dict) -> list[str]:
    """Valide un modèle JSON importé. Retourne la liste des champs fautifs
    (vide si le modèle est acceptable). ``None`` = non renseigné = accepté."""
    fautifs = []
    for champ, valeur in modele.items():
        spec = CHAMPS_MODELE.get(champ)
        if spec is None:
            continue  # clé inconnue : tolérée (le moteur fait des .get())
        valide, _attendu = spec
        if valeur is None:
            continue
        if not valide(valeur):
            fautifs.append(champ)
    niveaux = modele.get("niveaux")
    if niveaux is not None and not isinstance(niveaux, list):
        fautifs.append("niveaux")
    return fautifs


def appliquer_parametres(modele_complet: dict, valeurs: dict) -> tuple[list[str], list[str]]:
    """Règle de fusion (reproduit app_tk.py, étendue aux champs
    complémentaires) : une valeur fournie ne remplit le modèle que si la
    valeur actuelle est ``None`` (ou absente ; pour les deux quantités de
    travaux, ``None`` ou ``0``). Une valeur déjà présente gagne toujours.

    Retourne (champs_appliques, champs_ignores_deja_renseignes).
    """
    appliques, ignores = [], []
    for champ, valeur in valeurs.items():
        actuel = modele_complet.get(champ)
        if champ in ("nb_poteaux_a_chemiser", "surface_voiles_a_ajouter_m2"):
            deja_renseigne = actuel is not None and actuel != 0
        else:
            deja_renseigne = actuel is not None
        if deja_renseigne:
            ignores.append(champ)
        else:
            modele_complet[champ] = valeur
            appliques.append(champ)
    return appliques, ignores

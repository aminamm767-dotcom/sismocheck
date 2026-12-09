"""Moteur de diagnostic SismoCheck — Phase 6.
Pur Python, sans Robot. Lit un modèle JSON (voir exemples/).
Règle d'or : aucun article, coefficient ou seuil RPS n'est inventé.
Chaque critère porte sa source et son niveau de confiance.
Seuils non confirmés dans le texte officiel -> 'non vérifiable'.
"""
from __future__ import annotations
from dataclasses import dataclass, field

# [FAIT] RPS 2000, version 2011 : décret 2-02-177 (2002), modifié par
# décret 2-12-682 du 28/05/2013. Décret 2-24-766 du 22/10/2024 : reclassement
# de ~80 communes (Al Haouz, Marrakech, Chichaoua, Taroudant, Ouarzazate, Azilal).
# Sources web : ahmabtp.com, francobat.ma (voir DOSSIER_PHASES.md §3).
# [INCERTAIN] Valeurs exactes par commune et articles numérotés : à vérifier
# dans le texte officiel RPS 2000 version 2011 (Bulletin officiel / Ministère
# de l'Habitat) et avec l'encadrante, avant toute remise au prof.

# Zones d'accélération RPS 2011, 5 zones (sources secondaires concordantes)
# [FAIT - sources secondaires] Amax/g : 0:0.01, 1:0.07, 2:0.10, 3:0.14, 4:0.18
# [INCERTAIN] Le RPS 2000 d'origine utilisait 3 zones (0.01 / 0.08 / 0.16).
# Ne pas mélanger les deux zonages. Le moteur accepte la valeur A saisie
# par l'utilisateur / lue dans Robot, il ne la déduit pas de la ville.
ZONES_2011 = {0: 0.01, 1: 0.07, 2: 0.10, 3: 0.14, 4: 0.18}
# Coefficients de site RPS 2000 : S1=1.00, S2=1.20, S3=1.50
# [INCERTAIN] RPS 2011 : 5 types de sites annoncés par une source secondaire.
# Le moteur accepte S1/S2/S3 et, si un autre site est saisi, le signale.
SITES_2000 = {"S1": 1.00, "S2": 1.20, "S3": 1.50}
# Coefficients d'importance (priorité) : Classe I=1.30, II=1.20, III=1.00
# [FAIT - sources secondaires concordantes]
IMPORTANCE = {"I": 1.30, "II": 1.20, "III": 1.00}
# Coefficient de comportement k (RPS 2000, méthode statique équivalente)
# [FAIT - source secondaire, tableau reproduit dans un support de cours]
# Portiques ND1/ND2/ND3 : 2.00 / 3.50 / 5.00
# Portiques+refends : 2.00 / 3.00 / 4.00 ; Refends : 1.40 / 2.10 / 2.80
K_COMPORTEMENT = {
    ("portiques", "ND1"): 2.00, ("portiques", "ND2"): 3.50, ("portiques", "ND3"): 5.00,
    ("portiques_voiles", "ND1"): 2.00, ("portiques_voiles", "ND2"): 3.00, ("portiques_voiles", "ND3"): 4.00,
    ("voiles", "ND1"): 1.40, ("voiles", "ND2"): 2.10, ("voiles", "ND3"): 2.80,
}

@dataclass
class Critere:
    code: str
    nom: str
    statut: str  # conforme | non conforme | non vérifiable
    detail: str
    source: str
    confiance: str  # FAIT / HYPOTHÈSE / INCERTAIN

@dataclass
class Diagnostic:
    criteres: list = field(default_factory=list)
    score_risque: int = 0  # 0-100, 100 = risque maximal (indicatif)
    niveau: str = "indéterminé"
    recommandations: list = field(default_factory=list)

    def resume(self):
        nc = sum(1 for c in self.criteres if c.statut == "non conforme")
        nv = sum(1 for c in self.criteres if c.statut == "non vérifiable")
        ok = sum(1 for c in self.criteres if c.statut == "conforme")
        return {"conformes": ok, "non_conformes": nc, "non_verifiables": nv}


def _c(code, nom, statut, detail, source, confiance):
    return Critere(code, nom, statut, detail, source, confiance)


def diagnostiquer(m: dict) -> Diagnostic:
    """m : dict modèle JSON. Voir exemples/modele_conforme.json"""
    d = Diagnostic()
    add = d.criteres.append

    # --- R1 : paramètres sismiques présents ---
    zone = m.get("zone_acceleration")
    A = m.get("A")
    if A is None and zone in ZONES_2011:
        A = ZONES_2011[zone]
    if A is None:
        add(_c("R1", "Zone sismique / accélération A",
               "non vérifiable", "Ni zone (0-4) ni A saisis.",
               "RPS 2011, cartes de zonage par commune", "INCERTAIN"))
    else:
        add(_c("R1", "Zone sismique / accélération A",
               "conforme", f"A = {A} g (zone {zone}). Valeur à confirmer par commune (décret 2-24-766 pour 80 communes).",
               "RPS 2011, zonage par commune", "FAIT"))

    # --- R2 : classe / importance ---
    classe = m.get("classe_batiment")
    if classe in IMPORTANCE:
        add(_c("R2", "Classe du bâtiment / coefficient d'importance",
               "conforme", f"Classe {classe}, I = {IMPORTANCE[classe]}.",
               "RPS 2011, classes I/II/III", "FAIT"))
    else:
        add(_c("R2", "Classe du bâtiment / coefficient d'importance",
               "non vérifiable", "Classe non saisie (I, II ou III attendue).",
               "RPS 2011", "INCERTAIN"))

    # --- R3 : site ---
    site = m.get("site")
    if site in SITES_2000:
        add(_c("R3", "Site / coefficient S",
               "conforme", f"Site {site}, S = {SITES_2000[site]} (RPS 2000). À confirmer en RPS 2011 (5 types de sites).",
               "RPS 2000, classification des sites", "FAIT"))
    else:
        add(_c("R3", "Site / coefficient S",
               "non vérifiable", f"Site '{site}' non reconnu (S1/S2/S3 attendus, ou type RPS 2011 à saisir).",
               "RPS 2000 / 2011", "INCERTAIN"))

    # --- R4 : hauteur et période, méthode statique équivalente ---
    h = m.get("hauteur_totale_m")
    T = m.get("periode_fondamentale_s")
    if h is not None and h <= 60:
        add(_c("R4a", "Hauteur ≤ 60 m (méthode statique équivalente)",
               "conforme", f"Hauteur = {h} m.",
               "RPS 2000, conditions méthode statique équivalente", "FAIT"))
    elif h is not None:
        add(_c("R4a", "Hauteur ≤ 60 m (méthode statique équivalente)",
               "non conforme", f"Hauteur = {h} m > 60 m : méthode statique équivalente non applicable, méthode dynamique requise.",
               "RPS 2000, conditions méthode statique équivalente", "FAIT"))
    else:
        add(_c("R4a", "Hauteur ≤ 60 m", "non vérifiable", "Hauteur totale absente.", "RPS 2000", "INCERTAIN"))
    if T is not None and T <= 2.00:
        add(_c("R4b", "Période fondamentale T ≤ 2,00 s",
               "conforme", f"T = {T} s.",
               "RPS 2000, conditions méthode statique équivalente", "FAIT"))
    elif T is not None:
        add(_c("R4b", "Période fondamentale T ≤ 2,00 s",
               "non conforme", f"T = {T} s > 2,00 s : méthode statique équivalente non applicable.",
               "RPS 2000, conditions méthode statique équivalente", "FAIT"))
    else:
        add(_c("R4b", "Période fondamentale T ≤ 2,00 s",
               "non vérifiable", "Période non disponible (analyse modale non lancée ou non lue dans Robot).",
               "RPS 2000", "INCERTAIN"))

    # --- R5 : régularité en plan, saillies / rentrants ≤ 25 % ---
    # [FAIT - source secondaire] Exemple RPS 2000 : y1+y2 ≤ 0,25 × B et x1+x2 ≤ 0,25 × L
    Lx, Ly = m.get("longueur_m"), m.get("largeur_m")
    sx, sy = m.get("saillie_x_m"), m.get("saillie_y_m")
    if Lx and Ly and sx is not None and sy is not None:
        ok = (sx <= 0.25 * Lx) and (sy <= 0.25 * Ly)
        add(_c("R5", "Régularité en plan : saillies/rentrants ≤ 25 %",
               "conforme" if ok else "non conforme",
               f"Saillies X={sx} m / {Lx} m (limite {0.25*Lx:.2f} m), Y={sy} m / {Ly} m (limite {0.25*Ly:.2f} m).",
               "RPS 2000, art. 4.3.2.1 — critère saillies (à confirmer dans le texte officiel)", "FAIT"))
    else:
        add(_c("R5", "Régularité en plan : saillies/rentrants ≤ 25 %",
               "non vérifiable", "Dimensions en plan ou saillies absentes.", "RPS 2000, art. 4.3.2.1", "INCERTAIN"))

    # --- R6 : excentricité centre de masse / centre de rigidité ---
    # [FAIT] Règle citée : e ≤ 0,20 × sqrt(raideur torsion / raideur translation)
    # [INCERTAIN] Sans centre de rigidité calculé par Robot, non vérifiable.
    e = m.get("excentricite_m")
    if e is not None and m.get("limite_excentricite_m") is not None:
        lim = m["limite_excentricite_m"]
        add(_c("R6", "Excentricité masse/rigidité",
               "conforme" if e <= lim else "non conforme",
               f"e = {e} m, limite = {lim} m.",
               "RPS 2000, art. 4.3.2.1", "FAIT"))
    else:
        add(_c("R6", "Excentricité masse/rigidité",
               "non vérifiable", "Centre de rigidité / raideurs de torsion non extraits de Robot. À calculer dans Robot ou à saisir.",
               "RPS 2000, art. 4.3.2.1", "INCERTAIN"))

    # --- R7 : régularité en élévation, rigidité ≤ 30 %, masse ≤ 15 % ---
    # [FAIT - source secondaire] Variations entre deux étages successifs.
    niveaux = m.get("niveaux", [])
    if len(niveaux) >= 2 and all("rigidite" in n and "masse" in n for n in niveaux):
        pire_r, pire_m = 0.0, 0.0
        for a, b in zip(niveaux, niveaux[1:]):
            if a["rigidite"]:
                pire_r = max(pire_r, abs(b["rigidite"] - a["rigidite"]) / a["rigidite"])
            if a["masse"]:
                pire_m = max(pire_m, abs(b["masse"] - a["masse"]) / a["masse"])
        ok = pire_r <= 0.30 and pire_m <= 0.15
        add(_c("R7", "Régularité en élévation : rigidité ≤ 30 %, masse ≤ 15 %",
               "conforme" if ok else "non conforme",
               f"Variation max rigidité {pire_r*100:.1f} %, masse {pire_m*100:.1f} % entre étages successifs.",
               "RPS 2000, art. 4.3.2.1", "FAIT"))
    else:
        add(_c("R7", "Régularité en élévation",
               "non vérifiable", "Rigidité/masse par niveau absentes (à extraire de Robot ou à saisir).",
               "RPS 2000, art. 4.3.2.1", "INCERTAIN"))

    # --- R8 : effort tranchant à la base V = A·S·D·I·W / k ---
    # [FAIT] Formule RPS 2000. D (amplification dynamique) et W dépendent du
    # spectre et des charges : le moteur ne les invente pas.
    V_robot = m.get("effort_tranchant_base_robot_kN")
    V_rps = m.get("effort_tranchant_base_rps_kN")
    if V_robot is not None and V_rps is not None and V_rps > 0:
        ratio = V_robot / V_rps
        # Écart toléré : [HYPOTHÈSE à valider] 10 % — à fixer avec l'encadrante.
        ok = 0.90 <= ratio <= 1.10
        add(_c("R8", "Effort tranchant à la base (Robot vs RPS)",
               "conforme" if ok else "non conforme",
               f"V Robot = {V_robot} kN, V RPS = {V_rps} kN, ratio = {ratio:.2f}. Tolérance ±10 % [HYPOTHÈSE à valider].",
               "RPS 2000, V = A·S·D·I·W/k", "HYPOTHÈSE"))
    else:
        k = K_COMPORTEMENT.get((m.get("systeme_contreventement"), m.get("ductilite")))
        detail = f"k = {k}." if k else "k non déterminé (système/ductilité manquants)."
        add(_c("R8", "Effort tranchant à la base (Robot vs RPS)",
               "non vérifiable", f"V Robot ou V RPS absents. {detail} D et W à fournir par Robot / l'utilisateur.",
               "RPS 2000, V = A·S·D·I·W/k", "INCERTAIN"))

    # --- R9 : déplacement inter-étages ---
    # [INCERTAIN] Seuil RPS exact non confirmé par nos sources. Pas de valeur inventée.
    drift = m.get("deplacement_inter_etage_max_m")
    h_etage = m.get("hauteur_etage_m")
    seuil = m.get("seuil_drift_ratio")  # ex. 0.01 si confirmé par l'encadrante
    if drift is not None and h_etage and seuil:
        ratio = drift / h_etage
        add(_c("R9", "Déplacement inter-étages",
               "conforme" if ratio <= seuil else "non conforme",
               f"Déplacement {drift} m / hauteur étage {h_etage} m = {ratio:.3f}, seuil {seuil} [HYPOTHÈSE à valider].",
               "RPS 2000/2011 — seuil à confirmer dans le texte officiel", "HYPOTHÈSE"))
    else:
        add(_c("R9", "Déplacement inter-étages",
               "non vérifiable", "Déplacement inter-étages ou seuil non disponibles. Seuil RPS exact à confirmer — ne pas inventer.",
               "RPS 2000/2011", "INCERTAIN"))

    # --- Score / niveau / recommandations ---
    nc = sum(1 for c in d.criteres if c.statut == "non conforme")
    nv = sum(1 for c in d.criteres if c.statut == "non vérifiable")
    ok = sum(1 for c in d.criteres if c.statut == "conforme")
    total = max(1, len(d.criteres))
    # Score indicatif uniquement : non-conformité pèse plus que non-vérifiable.
    d.score_risque = min(100, int(round(100 * (nc * 1.0 + nv * 0.4) / total)))
    d.niveau = ("Risque élevé" if d.score_risque >= 60 else
                "Risque modéré" if d.score_risque >= 30 else
                "Risque faible / à confirmer" if nv == 0 else
                "Risque faible, mais incomplet")
    for c in d.criteres:
        if c.statut == "non conforme":
            d.recommandations.append(f"Corriger : {c.nom} — {c.detail}")
        elif c.statut == "non vérifiable":
            d.recommandations.append(f"Compléter : {c.nom} — {c.detail}")
    if nc == 0 and nv == 0:
        d.recommandations.append("Aucune non-conformité détectée sur les critères vérifiés. Ce pré-diagnostic ne remplace pas l'étude complète d'un ingénieur agréé.")
    d.recommandations.append("Pré-diagnostic indicatif uniquement : faire valider par un ingénieur agréé, notamment en cas de risque élevé.")
    return d

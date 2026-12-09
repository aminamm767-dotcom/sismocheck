"""Moteur de diagnostic SismoCheck — Phase 6, version RPS 2011 corrigée.
Pur Python, sans Robot. Lit un modèle JSON (voir exemples/).

RÈGLE D'OR : aucun article, coefficient ou seuil RPS n'est inventé.
Chaque critère porte sa source et son niveau de confiance.
Seuils non confirmés dans le texte officiel -> 'non vérifiable'.

CORRECTIONS RPS 2011 (09/12, sources secondaires concordantes — à relire
dans le texte officiel avant remise au prof) :
- La formule n'est PAS V = A·S·D·I·W/k avec A = accélération. C'est
  F = υ·S·D·I·W/K (éq. 6.1), où υ est le coefficient de VITESSE de zone
  (Tableau 5.1). L'ancienne version mélangeait RPS 2000 (A) et RPS 2011.
- υ (Tableau 5.1) : Zv 0-4 -> 0 / 0,07 / 0,10 / 0,13 / 0,17 m/s.
  Amax/g (Za) : 0,01 / 0,07 / 0,10 / 0,14 / 0,18 — sert au rapport Za/Zv
  et au spectre Sa/g = Za·D, pas directement à F.
- Sites (Tableau 5.2) : S1=1,0 ; S2=1,2 ; S3=1,4 ; S4=1,8 ; S5=spécialiste.
  L'ancienne valeur S3=1,50 venait du RPS 2000. CORRIGÉE.
- D (Tableau 5.3, §5.2.3.3) : fonction de T et du rapport Za/Zv, voir
  facteur_dynamique() ci-dessous. Plus aucun D inventé, plus aucun D absent.
- Déplacements (§8.4, éq. 8.3-8.4) : K·Δel ≤ 0,007·h (classe I),
  K·Δel ≤ 0,010·h (classes II et III) ; Δg ≤ 0,004·H.
  Stabilité (§8.2.3) : θ = K·W·Δel/(V·h), stable si θ ≤ 0,10.
- Période (§6.3) : portiques BA T = 0,075·H^(3/4) ; voiles T = 0,09·H/√L.
- Sources : texte RPS 2011 reproduit (SlideShare/Scribd), application
  de vérification RPS 2011 (github.com/km1965/MK-Verifications_Sismique-RPS2011,
  tableaux 5.1/5.2/5.3, 3.1/3.2/3.3, §6.3, §8.4), Neogenesis (article
  NC-02-18-08-52). [FAIT - sources secondaires] = trois sources concordantes,
  texte officiel à relire pour confirmation finale.

STATUTS : 'conforme' | 'non conforme' | 'non vérifiable'
           + 'renseigné' (valeur saisie et valide, ce n'est pas une
             conformité — ex. R1-R3) et 'hors domaine' (condition
             d'applicabilité, ex. H > 60 m — ce n'est pas un défaut du
             bâtiment). 'renseigné' et 'hors domaine' sont EXCLUS du score.
"""
from __future__ import annotations
from dataclasses import dataclass, field

# RPS 2000 version 2011 : décret 2-02-177 (2002), modifié par décret
# 2-12-682 du 28/05/2013. Décret 2-24-766 du 22/10/2024 : reclassement
# de ~80 communes (Al Haouz, Marrakech, Chichaoua, Taroudant, Ouarzazate, Azilal).
# [INCERTAIN] Valeurs exactes par commune : à vérifier dans le texte officiel
# (Bulletin officiel / Ministère de l'Habitat) et avec l'encadrante.

# Tableau 5.1 — coefficient de vitesse υ par zone de vitesse Zv
# [FAIT - sources secondaires concordantes]
VITESSE_ZONE = {0: 0.00, 1: 0.07, 2: 0.10, 3: 0.13, 4: 0.17}
# Zones d'accélération Za (Amax/g) — pour le rapport Za/Zv et le spectre.
# [FAIT - sources secondaires]
ACCELERATION_ZONE = {0: 0.01, 1: 0.07, 2: 0.10, 3: 0.14, 4: 0.18}
# Tableau 5.2 — coefficient de site S (RPS 2011)
# [FAIT - sources secondaires concordantes] S5 : valeur par un spécialiste.
SITES_2011 = {"S1": 1.00, "S2": 1.20, "S3": 1.40, "S4": 1.80, "S5": None}
# Tableau 3.1 — coefficient de priorité I
# [FAIT - sources secondaires concordantes]
IMPORTANCE = {"I": 1.30, "II": 1.20, "III": 1.00}
# Tableau 3.3 — facteur de comportement K
# [FAIT - sources secondaires concordantes]
K_COMPORTEMENT = {
    ("portiques", "ND1"): 2.00, ("portiques", "ND2"): 3.50, ("portiques", "ND3"): 5.00,
    ("portiques_voiles", "ND1"): 2.00, ("portiques_voiles", "ND2"): 3.00, ("portiques_voiles", "ND3"): 4.00,
    ("voiles", "ND1"): 1.40, ("voiles", "ND2"): 2.10, ("voiles", "ND3"): 2.80,
    ("voiles_couples", "ND1"): 1.80, ("voiles_couples", "ND2"): 2.50, ("voiles_couples", "ND3"): 3.50,
}
# Tableau 3.2 — ductilité requise selon classe et υ (Tableau 3.2, art. 3.3.3)
DUCTILITE_REQUISE = {
    "I": [(0.10, "ND1"), (0.20, "ND2"), (float("inf"), "ND3")],
    "II": [(0.10, "ND1"), (0.20, "ND2"), (float("inf"), "ND3")],
    "III": [(0.10, "ND1"), (0.20, "ND1"), (float("inf"), "ND2")],
}


def ductilite_requise(classe: str, upsilon: float) -> str | None:
    for seuil, nd in DUCTILITE_REQUISE.get(classe, []):
        if upsilon <= seuil:
            return nd
    return None


def facteur_dynamique(T: float, za: int, zv: int) -> float:
    """Facteur d'amplification dynamique D — Tableau 5.3 (§5.2.3.3).
    [FAIT - sources secondaires concordantes]"""
    if za < zv:
        rapport = -1
    elif za == zv:
        rapport = 0
    else:
        rapport = 1
    if T <= 0.25:
        return { -1: 1.90, 0: 2.50, 1: 3.50 }[rapport]
    if T <= 0.50:
        return { -1: 1.90, 0: -2.4 * T + 3.10, 1: -6.4 * T + 5.10 }[rapport]
    return 1.20 / (T ** (2.0 / 3.0))


def periode_estimee(hauteur_m: float, systeme: str | None, longueur_m: float | None) -> float | None:
    """Période fondamentale forfaitaire — §6.3, éq. 6.4-6.6.
    [FAIT - sources secondaires concordantes]"""
    if hauteur_m is None or hauteur_m <= 0:
        return None
    if systeme == "voiles" and longueur_m:
        return 0.09 * hauteur_m / (longueur_m ** 0.5)
    return 0.075 * (hauteur_m ** 0.75)


def facteur_k(m: dict, upsilon: float | None) -> float | None:
    systeme, duct = m.get("systeme_contreventement"), m.get("ductilite")
    if systeme and duct:
        return K_COMPORTEMENT.get((systeme, duct))
    if systeme and upsilon is not None and m.get("classe_batiment"):
        nd = ductilite_requise(m["classe_batiment"], upsilon)
        if nd:
            return K_COMPORTEMENT.get((systeme, nd))
    return None


@dataclass
class Critere:
    code: str
    nom: str
    statut: str  # conforme | non conforme | non vérifiable | renseigné | hors domaine
    detail: str
    source: str
    confiance: str  # FAIT / HYPOTHÈSE / INCERTAIN


@dataclass
class Diagnostic:
    criteres: list = field(default_factory=list)
    score_risque: int = 0  # 0-100, 100 = risque maximal (indicatif)
    niveau: str = "indéterminé"
    recommandations: list = field(default_factory=list)
    # Valeurs RPS 2011 calculées par le moteur (None si données manquantes)
    facteur_D: float | None = None
    periode_calculee_s: float | None = None
    effort_tranchant_rps_kN: float | None = None

    def resume(self):
        return {
            "conformes": sum(1 for c in self.criteres if c.statut == "conforme"),
            "non_conformes": sum(1 for c in self.criteres if c.statut == "non conforme"),
            "non_verifiables": sum(1 for c in self.criteres if c.statut == "non vérifiable"),
            "renseignes": sum(1 for c in self.criteres if c.statut == "renseigné"),
            "hors_domaine": sum(1 for c in self.criteres if c.statut == "hors domaine"),
        }


def _c(code, nom, statut, detail, source, confiance):
    return Critere(code, nom, statut, detail, source, confiance)


def diagnostiquer(m: dict) -> Diagnostic:
    """m : dict modèle JSON. Voir exemples/modele_conforme.json"""
    d = Diagnostic()
    add = d.criteres.append

    # --- Paramètres sismiques de base ---
    zv = m.get("zone_vitesse", m.get("zone_acceleration"))
    za = m.get("zone_acceleration", m.get("zone_vitesse"))
    upsilon = VITESSE_ZONE.get(zv) if isinstance(zv, int) else None
    # Compat : ancienne clé "A" = accélération Za
    if m.get("A") is not None and za is None:
        za = next((z for z, a in ACCELERATION_ZONE.items() if a == m["A"]), None)

    # --- R1 : zone sismique (renseigné, pas "conforme") ---
    if upsilon is not None:
        add(_c("R1", "Zone sismique / coefficient de vitesse υ",
               "renseigné", f"Zv = {zv}, υ = {upsilon} m/s ; Za = {za} (Amax/g = {ACCELERATION_ZONE.get(za)}). Valeur à confirmer par commune (décret 2-24-766 pour 80 communes).",
               "RPS 2011, Tableau 5.1, zonage par commune", "FAIT"))
    else:
        add(_c("R1", "Zone sismique / coefficient de vitesse υ",
               "non vérifiable", "Ni zone de vitesse Zv (0-4) ni zone d'accélération Za saisies.",
               "RPS 2011, cartes de zonage par commune", "INCERTAIN"))

    # --- R2 : classe / importance (renseigné) ---
    classe = m.get("classe_batiment")
    if classe in IMPORTANCE:
        add(_c("R2", "Classe du bâtiment / coefficient de priorité I",
               "renseigné", f"Classe {classe}, I = {IMPORTANCE[classe]}.",
               "RPS 2011, Tableau 3.1", "FAIT"))
    else:
        add(_c("R2", "Classe du bâtiment / coefficient de priorité I",
               "non vérifiable", "Classe non saisie (I, II ou III attendue).",
               "RPS 2011", "INCERTAIN"))

    # --- R3 : site (renseigné ; S5 = spécialiste -> non vérifiable) ---
    site = m.get("site")
    if site in SITES_2011 and SITES_2011[site] is not None:
        add(_c("R3", "Site / coefficient S",
               "renseigné", f"Site {site}, S = {SITES_2011[site]} (RPS 2011, Tableau 5.2).",
               "RPS 2011, Tableau 5.2", "FAIT"))
    elif site == "S5":
        add(_c("R3", "Site / coefficient S",
               "non vérifiable", "Site S5 : coefficient à établir par un spécialiste.",
               "RPS 2011, Tableau 5.2", "FAIT"))
    else:
        add(_c("R3", "Site / coefficient S",
               "non vérifiable", f"Site '{site}' non reconnu (S1 à S5 attendus).",
               "RPS 2011, Tableau 5.2", "INCERTAIN"))

    # --- R4 : hauteur et période — domaine de la méthode statique (§6.2.1.2) ---
    # "hors domaine" : condition d'applicabilité, pas un défaut du bâtiment.
    h = m.get("hauteur_totale_m")
    T = m.get("periode_fondamentale_s")
    if T is None and h is not None and m.get("systeme_contreventement"):
        # Estimation forfaitaire §6.3 : seulement si le système est connu
        # (sinon, ex. maquette d'essai, on n'invente pas de période).
        T = periode_estimee(h, m.get("systeme_contreventement"), m.get("longueur_m"))
        d.periode_calculee_s = T
    if h is not None and h <= 60:
        add(_c("R4a", "Hauteur ≤ 60 m (méthode statique équivalente)",
               "conforme", f"Hauteur = {h} m.",
               "RPS 2011, §6.2.1.2", "FAIT"))
    elif h is not None:
        add(_c("R4a", "Hauteur ≤ 60 m (méthode statique équivalente)",
               "hors domaine", f"Hauteur = {h} m > 60 m : méthode statique équivalente non applicable, approche dynamique requise. Ce n'est pas un défaut du bâtiment.",
               "RPS 2011, §6.2.1.2", "FAIT"))
    else:
        add(_c("R4a", "Hauteur ≤ 60 m", "non vérifiable", "Hauteur totale absente.", "RPS 2011", "INCERTAIN"))
    if T is not None and T <= 2.00:
        src = "mesurée (modale Robot)" if m.get("periode_fondamentale_s") is not None else "estimée §6.3"
        add(_c("R4b", "Période fondamentale T ≤ 2,00 s",
               "conforme", f"T = {T:.2f} s ({src}).",
               "RPS 2011, §6.2.1.2 / §6.3", "FAIT"))
    elif T is not None:
        add(_c("R4b", "Période fondamentale T ≤ 2,00 s",
               "hors domaine", f"T = {T:.2f} s > 2,00 s : méthode statique équivalente non applicable, approche dynamique requise.",
               "RPS 2011, §6.2.1.2", "FAIT"))
    else:
        add(_c("R4b", "Période fondamentale T ≤ 2,00 s",
               "non vérifiable", "Période non disponible (analyse modale non lancée ou non lue dans Robot) et hauteur absente pour l'estimer.",
               "RPS 2011", "INCERTAIN"))

    # --- R5 : régularité en plan ---
    Lx, Ly = m.get("longueur_m"), m.get("largeur_m")
    sx, sy = m.get("saillie_x_m"), m.get("saillie_y_m")
    if Lx and Ly and sx is not None and sy is not None:
        ok = (sx <= 0.25 * Lx) and (sy <= 0.25 * Ly)
        add(_c("R5", "Régularité en plan : saillies/rentrants ≤ 25 %",
               "conforme" if ok else "non conforme",
               f"Saillies X={sx} m / {Lx} m (limite {0.25*Lx:.2f} m), Y={sy} m / {Ly} m (limite {0.25*Ly:.2f} m).",
               "RPS 2011, §3.2.1 (saillies a+b ≤ 0,25·B)", "FAIT"))
    else:
        add(_c("R5", "Régularité en plan : saillies/rentrants ≤ 25 %",
               "non vérifiable", "Dimensions en plan ou saillies absentes.", "RPS 2011, §3.2.1", "INCERTAIN"))
    # R5b : élancement en plan L/B ≤ 3,5 (§3.2.1.d) — calculable dès que L et B sont connus
    if Lx and Ly:
        ratio_lb = max(Lx, Ly) / min(Lx, Ly)
        add(_c("R5b", "Élancement en plan L/B ≤ 3,5",
               "conforme" if ratio_lb <= 3.5 else "non conforme",
               f"L/B = {ratio_lb:.2f} ({Lx} m / {Ly} m).",
               "RPS 2011, §3.2.1.d", "FAIT"))
    else:
        add(_c("R5b", "Élancement en plan L/B ≤ 3,5",
               "non vérifiable", "Dimensions en plan absentes.", "RPS 2011, §3.2.1.d", "INCERTAIN"))

    # --- R6 : excentricité centre de masse / centre de rigidité ---
    e = m.get("excentricite_m")
    if e is not None and m.get("limite_excentricite_m") is not None:
        lim = m["limite_excentricite_m"]
        add(_c("R6", "Excentricité masse/rigidité",
               "conforme" if e <= lim else "non conforme",
               f"e = {e} m, limite = {lim} m.",
               "RPS 2011, §3.2.1.c", "FAIT"))
    else:
        add(_c("R6", "Excentricité masse/rigidité",
               "non vérifiable", "Centre de rigidité / raideurs de torsion non extraits de Robot. À calculer dans Robot ou à saisir.",
               "RPS 2011, §3.2.1.c", "INCERTAIN"))

    # --- R7 : régularité en élévation, rigidité et masse ≤ 30 % (§3.2.2) ---
    niveaux = m.get("niveaux", [])
    if len(niveaux) >= 2 and all("rigidite" in n and "masse" in n for n in niveaux):
        pire_r, pire_m = 0.0, 0.0
        for a, b in zip(niveaux, niveaux[1:]):
            if a["rigidite"]:
                pire_r = max(pire_r, abs(b["rigidite"] - a["rigidite"]) / a["rigidite"])
            if a["masse"]:
                pire_m = max(pire_m, abs(b["masse"] - a["masse"]) / a["masse"])
        ok = pire_r <= 0.30 and pire_m <= 0.30
        add(_c("R7", "Régularité en élévation : rigidité et masse ≤ 30 %",
               "conforme" if ok else "non conforme",
               f"Variation max rigidité {pire_r*100:.1f} %, masse {pire_m*100:.1f} % entre étages successifs.",
               "RPS 2011, §3.2.2", "FAIT"))
    else:
        add(_c("R7", "Régularité en élévation",
               "non vérifiable", "Rigidité/masse par niveau absentes (à extraire de Robot ou à saisir).",
               "RPS 2011, §3.2.2", "INCERTAIN"))

    # --- R8 : effort tranchant à la base F = υ·S·D·I·W/K (éq. 6.1) ---
    K = facteur_k(m, upsilon)
    W = m.get("poids_total_kN")
    S = SITES_2011.get(site) if site else None
    I = IMPORTANCE.get(classe) if classe else None
    V_rps = None
    if upsilon is not None and S and I and K and W and T is not None and za is not None and zv is not None:
        D = facteur_dynamique(T, za, zv)
        d.facteur_D = D
        V_rps = upsilon * S * D * I * W / K
        d.effort_tranchant_rps_kN = V_rps
    elif m.get("effort_tranchant_base_rps_kN") is not None:
        V_rps = m["effort_tranchant_base_rps_kN"]
        d.effort_tranchant_rps_kN = V_rps
    V_robot = m.get("effort_tranchant_base_robot_kN")
    if V_robot is not None and V_rps is not None and V_rps > 0:
        ratio = V_robot / V_rps
        # §6.4.1.b : l'effort dynamique doit rester ≥ 0,90 × l'effort statique.
        # Un effort Robot SUPÉRIEUR est du côté sûr : conforme, pas "non conforme".
        if ratio < 0.90:
            statut, detail = "non conforme", f"V Robot = {V_robot} kN < 0,90 × V RPS = {V_rps:.0f} kN (ratio {ratio:.2f}) : effort dynamique sous-estimé."
        elif ratio <= 1.10:
            statut, detail = "conforme", f"V Robot = {V_robot} kN, V RPS = {V_rps:.0f} kN, ratio = {ratio:.2f}."
        else:
            statut, detail = "conforme", f"V Robot = {V_robot} kN > V RPS = {V_rps:.0f} kN (ratio {ratio:.2f}) : effort supérieur, du côté sûr — vérifier l'origine de l'écart."
        add(_c("R8", "Effort tranchant à la base (Robot vs RPS 2011)",
               statut, detail + f" F = υ·S·D·I·W/K, D = {d.facteur_D:.2f}" if d.facteur_D else detail,
               "RPS 2011, éq. 6.1 / §6.4.1.b", "FAIT"))
    elif V_rps is not None:
        add(_c("R8", "Effort tranchant à la base (Robot vs RPS 2011)",
               "renseigné", f"V RPS calculé = {V_rps:.0f} kN (υ={upsilon}, S={S}, D={d.facteur_D:.2f}, I={I}, K={K}, W={W} kN). V Robot absent : à comparer.",
               "RPS 2011, éq. 6.1", "FAIT"))
    else:
        manquants = [n for n, v in [("υ", upsilon), ("S", S), ("I", I), ("K", K), ("W", W), ("T", T)] if v is None]
        add(_c("R8", "Effort tranchant à la base (Robot vs RPS 2011)",
               "non vérifiable", f"V RPS non calculable : manquent {', '.join(manquants)}. D et W à fournir par Robot / l'utilisateur.",
               "RPS 2011, éq. 6.1", "INCERTAIN"))

    # --- R9 : déplacement inter-étages (§8.4) ---
    drift = m.get("deplacement_inter_etage_max_m")
    h_etage = m.get("hauteur_etage_m")
    if drift is not None and h_etage and K and classe:
        limite_ratio = 0.007 if classe == "I" else 0.010
        # K·Δel ≤ limite·h  <=>  Δel ≤ limite·h / K
        lim_m = limite_ratio * h_etage / K
        add(_c("R9", "Déplacement inter-étages K·Δel ≤ 0,007·h (I) / 0,010·h (II, III)",
               "conforme" if drift <= lim_m else "non conforme",
               f"Δel = {drift} m, limite = {lim_m:.3f} m (K·Δel = {K*drift:.3f} m ≤ {limite_ratio}·{h_etage} = {limite_ratio*h_etage:.3f} m).",
               "RPS 2011, §8.4, éq. 8.3", "FAIT"))
    else:
        add(_c("R9", "Déplacement inter-étages",
               "non vérifiable", "Déplacement inter-étages, hauteur d'étage, K ou classe manquants.",
               "RPS 2011, §8.4", "INCERTAIN"))

    # --- R10 : déplacement latéral global Δg ≤ 0,004·H (§8.4, éq. 8.4) ---
    dg = m.get("deplacement_global_max_m")
    if dg is not None and h:
        lim_g = 0.004 * h
        add(_c("R10", "Déplacement latéral global Δg ≤ 0,004·H",
               "conforme" if dg <= lim_g else "non conforme",
               f"Δg = {dg} m, limite = {lim_g:.3f} m (H = {h} m).",
               "RPS 2011, §8.4, éq. 8.4", "FAIT"))
    else:
        add(_c("R10", "Déplacement latéral global",
               "non vérifiable", "Déplacement global ou hauteur totale absents.",
               "RPS 2011, §8.4", "INCERTAIN"))

    # --- R11 : stabilité au renversement θ = K·W·Δel/(V·h) (§8.2.3) ---
    V_ref = V_robot if V_robot is not None else V_rps
    if drift is not None and h_etage and K and W and V_ref:
        theta = K * W * drift / (V_ref * h_etage)
        if theta <= 0.10:
            statut, detail = "conforme", f"θ = {theta:.3f} ≤ 0,10 : stable."
        elif theta <= 0.20:
            statut, detail = "non conforme", f"θ = {theta:.3f} (0,10–0,20) : effet du 2nd ordre à prendre en compte."
        else:
            statut, detail = "non conforme", f"θ = {theta:.3f} > 0,20 : stabilité non assurée."
        add(_c("R11", "Stabilité au renversement θ ≤ 0,10",
               statut, detail, "RPS 2011, §8.2.3", "FAIT"))
    else:
        add(_c("R11", "Stabilité au renversement",
               "non vérifiable", "W, Δel, V ou hauteur d'étage manquants pour calculer θ.",
               "RPS 2011, §8.2.3", "INCERTAIN"))

    # --- Score / niveau / recommandations ---
    # 'renseigné' et 'hors domaine' sont exclus du score.
    nc = sum(1 for c in d.criteres if c.statut == "non conforme")
    nv = sum(1 for c in d.criteres if c.statut == "non vérifiable")
    total = sum(1 for c in d.criteres if c.statut in ("conforme", "non conforme", "non vérifiable"))
    total = max(1, total)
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
        elif c.statut == "hors domaine":
            d.recommandations.append(f"Hors domaine de la méthode statique : {c.nom} — {c.detail}")
    if nc == 0 and nv == 0:
        d.recommandations.append("Aucune non-conformité détectée sur les critères vérifiés. Ce pré-diagnostic ne remplace pas l'étude complète d'un ingénieur agréé.")
    d.recommandations.append("Pré-diagnostic indicatif uniquement : faire valider par un ingénieur agréé, notamment en cas de risque élevé.")
    return d

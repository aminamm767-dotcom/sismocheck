"""Extracteur Robot — Phase 5, version révisée. WINDOWS UNIQUEMENT.
Robot Structural Analysis Professional + licence Autodesk requises.

ENGAGEMENT RÉALISTE
- Aucun fichier de projet n'est modifié : l'original n'est lu qu'une fois (copie),
  puis comparé (SHA-256 + taille + date de modification) avant/après.
  L'original n'est PAS touché : pas de chmod, pas de changement de droits.
- Robot lui-même peut écrire ses propres préférences / liste des fichiers récents :
  on ne peut pas garantir que le logiciel est "strictement intact".

RÈGLES DE SÉCURITÉ
- On refuse de démarrer si un Robot est déjà ouvert (la création COM pourrait
  s'attacher à la session de l'utilisateur) [INCERTAIN : comportement à tester].
- On repère le(s) processus Robot NOUVEAUX créés par nous (liste avant/après) ;
  seuls ceux-là peuvent être terminés, jamais un autre Robot.
- Aucune sauvegarde. Calculate() seulement avec --calcul.
- Timeout réel : au-delà, on termine NOS processus Robot.
- Aucun appel Robot en échec n'est transformé en "0" : valeur None + avertissement.

V1 : l'extracteur ne lit QUE des comptages (nœuds, barres, cas). Aucun résultat
(période, effort tranchant, niveaux...) n'est lu : ces champs restent None et le
moteur les marque "non vérifiable". [INCERTAIN] Tous les noms RobotOM sont à
confirmer par un test sur un vrai .rtd.
"""
from __future__ import annotations

import argparse
import csv
import gc
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

# [INCERTAIN] Nom du processus Robot : à vérifier dans le Gestionnaire des tâches.
NOMS_PROCESSUS_ROBOT = {"robot.exe"}


# --------------------------------------------------------------------------
# Fichiers : copie + empreinte (testable sur Linux)
# --------------------------------------------------------------------------
def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def empreinte(path: Path) -> dict:
    st = path.stat()
    return {"sha256": sha256(path), "taille": st.st_size, "mtime_ns": st.st_mtime_ns}


def preparer_copie(original: Path, dossier_tmp: Path) -> tuple[Path, dict]:
    """Copie l'original (lecture seule, droits inchangés). Rend (copie, empreinte_avant)."""
    if not original.exists():
        raise FileNotFoundError(f"Fichier introuvable : {original}")
    if original.suffix.lower() != ".rtd":
        raise ValueError("SismoCheck V1 : seul le format .rtd est accepté.")
    avant = empreinte(original)
    dossier_tmp.mkdir(parents=True, exist_ok=True)
    copie = dossier_tmp / original.name
    shutil.copyfile(original, copie)
    return copie, avant


def verifier_original(original: Path, avant: dict) -> bool:
    """Vrai si l'original est identique (hash, taille, date de modification)."""
    try:
        return empreinte(original) == avant
    except OSError:
        return False


# --------------------------------------------------------------------------
# Processus : ne toucher qu'à NOS instances de Robot
# --------------------------------------------------------------------------
def pids_robot() -> set[int]:
    if sys.platform != "win32":
        return set()
    try:
        sortie = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True,
                                text=True, timeout=15, check=False).stdout
    except (OSError, subprocess.SubprocessError) as e:
        # Ne pas supposer "aucun Robot" si on ne peut pas le savoir.
        raise RuntimeError(f"Impossible de lister les processus : {e!r}")
    pids: set[int] = set()
    for ligne in csv.reader(sortie.splitlines()):
        if len(ligne) >= 2 and ligne[0].lower() in NOMS_PROCESSUS_ROBOT:
            try:
                pids.add(int(ligne[1]))
            except ValueError:
                pass
    return pids


def terminer_nos_processus(pids: set[int], grace_s: int = 10) -> list[int]:
    """Attend la fermeture normale, puis force la fin des SEULS pids donnés."""
    if not pids:
        return []
    fin = time.time() + grace_s
    while time.time() < fin and pids & pids_robot():
        time.sleep(0.5)
    restants = sorted(pids & pids_robot())
    for pid in restants:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, check=False)
    return restants


def _executer_avec_timeout(fn, timeout_s: int, suivi: dict):
    res: dict = {}

    def cible():
        try:
            res["ok"] = fn()
        except BaseException as e:  # noqa: BLE001
            res["err"] = e

    t = threading.Thread(target=cible, daemon=True)
    t.start()
    t.join(timeout_s)
    if t.is_alive():
        terminer_nos_processus(set(suivi.get("pids", set())), grace_s=0)
        t.join(10)
        raise TimeoutError(f"Robot n'a pas répondu en {timeout_s} s : nos processus ont été terminés.")
    if "err" in res:
        raise res["err"]
    return res["ok"]


# --------------------------------------------------------------------------
# Partie Robot — Windows uniquement
# --------------------------------------------------------------------------
def _trouver_dll() -> str:
    base = Path(r"C:\Program Files\Autodesk")
    trouvees = sorted(base.rglob("Interop.RobotOM.dll"), reverse=True)  # version la plus récente d'abord
    if not trouvees:
        raise FileNotFoundError("Interop.RobotOM.dll introuvable. Utilisez --dll.")
    return str(trouvees[0])


def _essayer(fn, nom: str, avert: list):
    """Exécute un appel Robot ; en cas d'échec : None + avertissement (jamais 0)."""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        avert.append(f"{nom} : lecture impossible ({e!r})")
        return None


# --------------------------------------------------------------------------
# Géométrie — pur Python, testable sans Robot
# --------------------------------------------------------------------------
def analyser_noeuds(coords: list) -> dict:
    """coords : [(x, y, z), ...] en mètres. Dérive plan, hauteur, niveaux.
    Les niveaux sont les cotes Z distinctes (arrondies au cm) des nœuds.
    Saillies : NON calculables depuis la seule boîte englobante — restent None.
    """
    if not coords:
        return {"longueur_m": None, "largeur_m": None, "hauteur_totale_m": None,
                "niveaux": [], "nb_niveaux": None, "surface_totale_m2": None}
    xs = [c[0] for c in coords]; ys = [c[1] for c in coords]; zs = [c[2] for c in coords]
    longueur = round(max(xs) - min(xs), 3)
    largeur = round(max(ys) - min(ys), 3)
    zmin, zmax = min(zs), max(zs)
    hauteur = round(zmax - zmin, 3)
    cotes = sorted({round(z, 2) for z in zs})
    niveaux = []
    for i, z in enumerate(cotes):
        if i == 0:
            continue  # cote de base (sol / fondations)
        niveaux.append({"nom": f"Niveau {i}", "z_m": z,
                        "hauteur_m": round(z - cotes[i - 1], 3),
                        "nb_noeuds": sum(1 for c in coords if round(c[2], 2) == z)})
    nb_niv = len(niveaux) if niveaux else None
    surface = round(longueur * largeur * nb_niv, 1) if nb_niv else None
    return {"longueur_m": longueur, "largeur_m": largeur, "hauteur_totale_m": hauteur,
            "niveaux": niveaux, "nb_niveaux": nb_niv, "surface_totale_m2": surface}


def _lire_coordonnees_noeuds(s, avert: list) -> list:
    """Lit (x, y, z) de chaque nœud structurel.
    [FAIT - code tiers] IRobotNode.X/Y/Z et IsCalc (pyrobotstructural,
    wrapper non officiel mais code réel contre RobotOM). Exclut les nœuds
    de calcul (éléments finis) quand IsCalc est disponible."""
    def lire():
        col = s.Nodes.GetAll()
        coords = []
        for i in range(1, int(col.Count) + 1):
            n = col.Get(i)
            try:
                if getattr(n, "IsCalc", False):
                    continue
            except Exception:  # noqa: BLE001
                pass
            coords.append((float(n.X), float(n.Y), float(n.Z)))
        return coords
    return _essayer(lire, "coordonnées des nœuds", avert) or []


def _trouver_cas_sismique(cas_noms: list) -> str | None:
    for nom in cas_noms or []:
        bas = nom.lower()
        if "sism" in bas or "seism" in bas or bas in ("ex", "ey", "sx", "sy"):
            return nom
    return None


def _lire_resultats(s, cas_noms: list, avert: list) -> dict:
    """Tente de lire effort tranchant et déplacements (cas sismique).
    Période modale : NON lue (voir note ci-dessous).
    [INCERTAIN] Les chemins d'accès RobotOM ci-dessous sont à confirmer
    sur un vrai Robot : chaque échec donne None + avertissement, jamais 0,
    et n'empêche pas le reste de l'extraction.
    Chemins tentés : réactions Structure.Results.Nodes.Reactions.Value,
    déplacements Structure.Results.Nodes.Displacements.Value.
    """
    out = {"periode_fondamentale_s": None, "effort_tranchant_base_robot_kN": None,
           "deplacement_inter_etage_max_m": None, "deplacement_global_max_m": None,
           "resultats_lus": False}
    cas_sismique = _trouver_cas_sismique(cas_noms)
    if cas_sismique is None:
        avert.append("résultats : aucun cas sismique trouvé dans les cas de charges")
        return out
    # --- Réactions aux appuis : somme des FX/FY = effort tranchant à la base
    def reactions():
        total_fx = total_fy = 0.0
        col = s.Nodes.GetAll()
        for i in range(1, int(col.Count) + 1):
            n = col.Get(i)
            try:
                r = s.Results.Nodes.Reactions.Value(int(n.Number), cas_sismique)
                total_fx += float(r.FX); total_fy += float(r.FY)
            except Exception:  # noqa: BLE001
                continue
        if total_fx == 0.0 and total_fy == 0.0:
            return None
        return max(abs(total_fx), abs(total_fy))
    v = _essayer(reactions, "réactions / effort tranchant", avert)
    if v is not None:
        out["effort_tranchant_base_robot_kN"] = round(v, 1)
        out["resultats_lus"] = True
    # --- Déplacements des nœuds sous cas sismique
    def deplacements():
        ux_max = uy_max = 0.0
        col = s.Nodes.GetAll()
        for i in range(1, int(col.Count) + 1):
            n = col.Get(i)
            try:
                dep = s.Results.Nodes.Displacements.Value(int(n.Number), cas_sismique)
                ux_max = max(ux_max, abs(float(dep.UX)))
                uy_max = max(uy_max, abs(float(dep.UY)))
            except Exception:  # noqa: BLE001
                continue
        return max(ux_max, uy_max) or None
    dep_max = _essayer(deplacements, "déplacements des nœuds", avert)
    if dep_max is not None:
        out["deplacement_global_max_m"] = round(dep_max, 4)
        out["resultats_lus"] = True
    # --- Période modale : NON lue automatiquement en V1.1.
    # Motif connu (forum Autodesk) : CmpntFactory.Create(I_CT_RESULT_QUERY_PARAMS),
    # Selection.Set(I_OT_CASE, cas modal), SetParam(I_RPT_MODE, 1),
    # ResultIds I_EVT_MODAL_PERIOD, puis Structure.Results.Query(...).
    # [INCERTAIN] Les noms d'énumérations exacts dépendent de la version de
    # RobotOM et n'ont pas pu être validés sans Robot : on ne devine pas.
    # En attendant : lancer l'analyse modale dans Robot, lire T1, la saisir
    # dans l'interface (le moteur l'utilise) ou la mettre dans le JSON.
    # Si T est absente, le moteur l'estime par §6.3 quand le système est connu.
    avert.append("période modale : non lue automatiquement (RobotOM non validé) — saisir T1 depuis l'analyse modale Robot")
    return out


def extraire_modele(copie: Path, suivi: dict, autoriser_calcul: bool = False,
                    dll_path: str | None = None) -> dict:
    if sys.platform != "win32":
        raise RuntimeError("Extracteur Robot : Windows uniquement.")
    import clr  # pythonnet
    clr.AddReference(dll_path or _trouver_dll())
    import RobotOM as rbt

    avert: list = []
    app = None
    avant = pids_robot()
    try:
        app = rbt.RobotApplication()                 # instance neuve, jamais GetActiveObject
        suivi["pids"] = pids_robot() - avant         # nos processus, et eux seuls
        app.Visible = 0                              # [INCERTAIN] 0 / False selon version
        app.Interactive = 0                          # supprime les boîtes de dialogue
        app.Project.Open(str(copie))                 # [INCERTAIN] nom exact
        if not app.Project.IsActive:
            raise RuntimeError("Robot : le projet ne s'est pas ouvert.")
        s = app.Project.Structure
        # [INCERTAIN] GetAll()/Count/Get(i) (collections Robot indexées à partir de 1)
        def cas():
            col = s.Cases.GetAll()
            return [str(col.Get(i).Name) for i in range(1, int(col.Count) + 1)]
        cas_noms = _essayer(cas, "cas de charges", avert) or []
        coords = _lire_coordonnees_noeuds(s, avert)
        geo = analyser_noeuds(coords)
        nb_noeuds_total = _essayer(lambda: int(s.Nodes.GetAll().Count), "noeuds (total)", avert)
        if autoriser_calcul:
            app.Project.CalcEngine.Calculate()       # [INCERTAIN]
        resultats = _lire_resultats(s, cas_noms, avert)
        # Déplacement inter-étages : max des écarts de déplacement entre
        # niveaux successifs — non calculable ici sans déplacements par niveau :
        # on ne met pas le déplacement global à la place. Il reste None tant
        # que la lecture par niveau n'est pas écrite (à saisir sinon).
        modele = {
            "nb_noeuds": len(coords) if coords else nb_noeuds_total,
            "nb_noeuds_total": nb_noeuds_total,
            "nb_barres": _essayer(lambda: int(s.Bars.GetAll().Count), "barres", avert),
            "cas_de_charges": cas_noms,
            "cas_sismique": _trouver_cas_sismique(cas_noms),
            "zone_acceleration": None, "zone_vitesse": None, "A": None,
            "classe_batiment": None, "site": None,
            "systeme_contreventement": None, "ductilite": None,
            "hauteur_totale_m": geo["hauteur_totale_m"],
            "periode_fondamentale_s": resultats["periode_fondamentale_s"],
            "longueur_m": geo["longueur_m"], "largeur_m": geo["largeur_m"],
            "saillie_x_m": None, "saillie_y_m": None,   # None = inconnu (et non 0)
            "niveaux": geo["niveaux"], "nb_niveaux": geo["nb_niveaux"],
            "surface_totale_m2": geo["surface_totale_m2"],
            "effort_tranchant_base_robot_kN": resultats["effort_tranchant_base_robot_kN"],
            "effort_tranchant_base_rps_kN": None,
            "deplacement_inter_etage_max_m": None, "hauteur_etage_m": None,
            "deplacement_global_max_m": resultats["deplacement_global_max_m"],
            "resultats_lus": resultats["resultats_lus"],
        }
        if geo["niveaux"]:
            modele["hauteur_etage_m"] = geo["niveaux"][0]["hauteur_m"]
        modele["extraction_avertissements"] = avert
        return modele
    finally:
        if app is not None:
            for nom, action in (("Close", lambda: app.Project.Close()),
                                ("Quit", lambda: app.Quit())):
                try:
                    action()
                except Exception as e:  # noqa: BLE001
                    avert.append(f"fermeture {nom} : {e!r}")
            try:
                from System.Runtime.InteropServices import Marshal
                Marshal.ReleaseComObject(app)
            except Exception:  # noqa: BLE001
                pass
            del app
            gc.collect()


def main() -> int:
    ap = argparse.ArgumentParser(description="SismoCheck — extracteur Robot (Windows)")
    ap.add_argument("rtd", help="Fichier .rtd ORIGINAL (jamais modifié)")
    ap.add_argument("-o", "--sortie", default="modele.json")
    ap.add_argument("--calcul", action="store_true", help="Autoriser Calculate() sur la copie")
    ap.add_argument("--dll", default=None, help="Chemin Interop.RobotOM.dll")
    ap.add_argument("--timeout", type=int, default=120)
    args = ap.parse_args()
    original = Path(args.rtd).resolve()

    if sys.platform == "win32" and pids_robot():
        print("Robot est déjà ouvert. Fermez-le puis relancez (évite tout attachement à votre session).")
        return 3

    with tempfile.TemporaryDirectory(prefix="sismocheck_", ignore_cleanup_errors=True) as tmp:
        copie, avant = preparer_copie(original, Path(tmp))
        print(f"Original : {original}  SHA-256 : {avant['sha256'][:16]}…")
        suivi: dict = {"pids": set()}
        modele, erreur = None, None
        try:
            modele = _executer_avec_timeout(
                lambda: extraire_modele(copie, suivi, args.calcul, args.dll), args.timeout, suivi)
        except Exception as e:  # noqa: BLE001
            erreur = e
        finally:
            restants = terminer_nos_processus(set(suivi["pids"]))
            if restants:
                print(f"Processus Robot forcés à se fermer (les nôtres) : {restants}")
        ok = verifier_original(original, avant)
        print(f"Original inchangé (hash, taille, date) : {ok}")
        if not ok:
            print("ERREUR DE SÉCURITÉ : l'original a changé. Ne pas utiliser le résultat.")
            return 2
        if erreur is not None:
            print(f"Échec de l'extraction : {erreur!r}")
            return 1
        modele["fichier_source"] = original.name
        modele["sha256_original"] = avant["sha256"]
        Path(args.sortie).write_text(json.dumps(modele, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Modèle exporté : {args.sortie}")
        for a in modele.get("extraction_avertissements", []):
            print(f"  avertissement : {a}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

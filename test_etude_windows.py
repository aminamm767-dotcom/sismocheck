"""Test Windows de etude.rtd — Phase 9, version révisée (nouvelle API sécurité).
À lancer SUR WINDOWS, avec Robot installé + licence.
Usage :
    python test_etude_windows.py etude.rtd
Il demande zone / classe / site, puis :
  1) refuse si Robot est déjà ouvert,
  2) copie + empreinte (SHA-256, taille, mtime),
  3) extraction Robot en invisible, avec timeout, sans sauvegarde,
  4) vérification de l'original, diagnostic RPS + coût.
Ne pas lancer sous Linux/macOS.
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sismocheck.extracteur_robot import (
    preparer_copie, verifier_original, extraire_modele,
    pids_robot, terminer_nos_processus, _executer_avec_timeout,
)
from sismocheck.diagnostic import diagnostiquer
from sismocheck.cout import estimer
import tempfile

def main():
    if len(sys.argv) < 2:
        print("Usage : python test_etude_windows.py etude.rtd"); return 2
    if sys.platform == "win32" and pids_robot():
        print("Robot est déjà ouvert. Fermez-le puis relancez."); return 3
    original = Path(sys.argv[1]).resolve()
    zone = input("Zone d'accélération (0-4) : ").strip()
    classe = input("Classe du bâtiment (I/II/III) : ").strip() or "III"
    site = input("Site (S1/S2/S3) : ").strip() or "S2"
    with tempfile.TemporaryDirectory(prefix="sismocheck_", ignore_cleanup_errors=True) as tmp:
        copie, avant = preparer_copie(original, Path(tmp))
        print(f"SHA-256 avant : {avant['sha256']}")
        suivi = {"pids": set()}
        try:
            model = _executer_avec_timeout(
                lambda: extraire_modele(copie, suivi, autoriser_calcul=False), 120, suivi)
        except Exception as e:
            print(f"Échec de l'extraction : {e!r}")
            terminer_nos_processus(set(suivi["pids"]))
            return 1
        finally:
            terminer_nos_processus(set(suivi["pids"]))
        ok = verifier_original(original, avant)
        print(f"Original inchangé (hash, taille, date) : {ok}")
        if not ok:
            print("ERREUR : original modifié, arrêt."); return 2
        model["fichier_source"] = original.name
        model["sha256_original"] = avant["sha256"]
        model["zone_acceleration"] = int(zone)
        model["classe_batiment"] = classe
        model["site"] = site
        d = diagnostiquer(model)
        c = estimer(model, d)
        print(f"\nNiveau : {d.niveau} — score {d.score_risque}/100 — {d.resume()}")
        for crit in d.criteres:
            print(f"[{crit.statut}] {crit.code} {crit.nom} — {crit.detail}")
        print(f"Coût indicatif : {c['total_bas_DH']:,} – {c['total_haut_DH']:,} DH — {c['note']}")
        print("Limite V1 : l'extracteur ne lit que des comptages ; période, niveaux, "
              "effort tranchant et saillies restent None tant que la lecture des résultats n'est pas écrite.")
        out = Path("diagnostic_etude.json")
        out.write_text(json.dumps({"modele": model, "resume": d.resume(), "score": d.score_risque,
            "niveau": d.niveau, "criteres": [vars(x) for x in d.criteres],
            "cout": c, "recommandations": d.recommandations}, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Exporté : {out}")
        return 0

if __name__ == "__main__":
    raise SystemExit(main())

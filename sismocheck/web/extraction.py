"""Extraction .rtd en tâche de fond — SismoCheck v0.3 (BACKEND_PLAN_v0.3.md §4).

Principe : la copie uploadée devient « l'original » pour l'extracteur.
L'extracteur est appelé en SOUS-PROCESSUS (jamais de COM dans le processus
Flask), exactement comme app_tk.py le fait déjà :
``[sys.executable, "-m", "sismocheck.extracteur_robot", upload, "-o", modele,
"--timeout", "120"]`` avec un timeout sous-processus de 180 s.

La progression affichée est INDICATIVE par étapes (Robot n'émet pas
d'avancement réel) — l'UI l'indique explicitement.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

# Codes retour de l'extracteur (extracteur_robot.py main()).
CODE_SUCCES = 0
CODE_ECHEC = 1
CODE_ORIGINAL_MODIFIE = 2
CODE_ROBOT_OUVERT = 3

TIMEOUT_ROBOT_S = 120       # --timeout de l'extracteur
TIMEOUT_SOUS_PROCESSUS_S = 180  # marge de 60 s (démarrage + fermeture COM)
SEUIL_LECTURE_S = 10        # après 10 s, l'étape affichée passe à robot_lecture

# Étapes affichées (progression indicative, valeurs fixes).
ETAPES = {
    "upload": (5, "Envoi du fichier…"),
    "copie_verifiee": (15, "Copie vérifiée (SHA-256)…"),
    "robot_ouvert": (30, "Ouverture de Robot (copie, invisible)…"),
    "robot_lecture": (60, "Lecture du modèle dans Robot…"),
    "robot_ferme": (85, "Fermeture de Robot (sans sauvegarde)…"),
    "verification_original": (95, "Vérification de la copie (hash, taille, date)…"),
    "termine": (100, "Extraction réussie."),
    "echec": (None, "Extraction échouée."),
}

ERREURS = {
    "robot_deja_ouvert": "Robot est déjà ouvert. Fermez-le puis réessayez.",
    "original_modifie": ("ERREUR DE SÉCURITÉ : le fichier d'origine a changé "
                         "pendant l'extraction. Le résultat n'a pas été utilisé."),
    "extraction_echouee": "L'extraction a échoué.",
    "extraction_timeout": ("Robot n'a pas répondu en 120 s. Nos processus Robot "
                           "ont été terminés. Réessayez avec un modèle plus petit "
                           "ou vérifiez Robot."),
    "robot_indisponible": ("Robot Structural Analysis est introuvable ou sans "
                           "licence. Vérifiez l'installation Autodesk et la "
                           "licence, puis réessayez."),
}


def extraction_disponible() -> bool:
    """Extraction Robot : Windows uniquement. Fonction séparée (et non un
    test ``sys.platform`` en ligne) pour que les tests puissent la simuler
    sur Linux en mockant aussi le sous-processus."""
    return sys.platform == "win32"


class ExtractionEnCours(Exception):
    """Un job d'extraction est déjà actif (409 extraction_en_cours)."""


class GestionnaireExtraction:
    """Un seul job actif à la fois ; le dernier job est conservé, les anciens
    job_id répondent 404 job_inconnu."""

    def __init__(self, racine_projet: Path):
        self.racine_projet = Path(racine_projet)
        self._verrou = threading.Lock()
        self._actif = False
        self._job: dict | None = None
        self._dossier_job: Path | None = None

    def job_actif(self) -> bool:
        with self._verrou:
            return self._actif

    def job(self, job_id: str) -> dict | None:
        with self._verrou:
            if self._job and self._job["job_id"] == job_id:
                return dict(self._job)
            return None

    def demarrer(self, etat, chemin_upload: Path, nom_origine: str) -> str:
        """Crée le job et lance le worker. Lève ExtractionEnCours si un job
        est déjà actif. Le dossier temp du job précédent est supprimé."""
        with self._verrou:
            if self._actif:
                raise ExtractionEnCours()
            self._actif = True
            self._nettoyer_dossier_precedent()
            job_id = str(uuid.uuid4())
            dossier = Path(tempfile.mkdtemp(prefix="sismocheck_web_"))
            self._dossier_job = dossier
            job = {
                "job_id": job_id, "statut": "en_cours", "etape": "upload",
                "progression": 5, "message": ETAPES["upload"][1],
                "erreur": None, "modele_resume": None, "parametres_manquants": None,
            }
            self._job = job
            with etat.lock:
                etat.job = dict(job)
                etat.etape = "import_en_cours"
        thread = threading.Thread(
            target=self._worker, args=(etat, job_id, dossier, chemin_upload, nom_origine),
            daemon=True, name=f"sismocheck-extraction-{job_id[:8]}")
        thread.start()
        return job_id

    def _nettoyer_dossier_precedent(self):
        if self._dossier_job is not None:
            shutil.rmtree(self._dossier_job, ignore_errors=True)
            self._dossier_job = None

    def nettoyer(self):
        """Supprime le dossier temp du job courant (nouvel import / reset)."""
        with self._verrou:
            self._nettoyer_dossier_precedent()

    # -- mise à jour du job (état partagé avec la session) -----------------
    def _maj_job(self, etat, job_id, **champs):
        with self._verrou:
            if not self._job or self._job["job_id"] != job_id:
                return
            self._job.update(champs)
            copie = dict(self._job)
        with etat.lock:
            etat.job = copie

    def _etape(self, etat, job_id, nom_etape, message=None):
        progression, message_defaut = ETAPES[nom_etape]
        self._maj_job(etat, job_id, etape=nom_etape,
                      progression=progression,
                      message=message or message_defaut)

    def _echec(self, etat, job_id, code_erreur, details=None):
        self._maj_job(etat, job_id, statut="echec", etape="echec",
                      erreur={"code": code_erreur, "message": ERREURS[code_erreur],
                              "details": details or ""})
        # Un échec ne détruit pas le modèle / diagnostic déjà en session :
        # l'étape revient à ce qu'elle était avant le job.
        with etat.lock:
            if etat.diagnostic is not None:
                etat.etape = "diagnostic_pret"
            elif etat.modele is not None:
                etat.etape = "modele_charge"
            else:
                etat.etape = "aucun_modele"
        with self._verrou:
            self._actif = False

    def _worker(self, etat, job_id, dossier: Path, chemin_upload: Path, nom_origine: str):
        sortie = dossier / "modele.json"
        try:
            self._etape(etat, job_id, "copie_verifiee")
            self._etape(etat, job_id, "robot_ouvert")
            debut = time.monotonic()
            cmd = [sys.executable, "-m", "sismocheck.extracteur_robot",
                   str(chemin_upload), "-o", str(sortie),
                   "--timeout", str(TIMEOUT_ROBOT_S)]
            # Progression indicative : un minuteur fait passer l'étape à
            # robot_lecture après 10 s pendant que le sous-processus tourne.
            arret_minuteur = threading.Event()

            def minuteur():
                while not arret_minuteur.wait(1.0):
                    if time.monotonic() - debut >= SEUIL_LECTURE_S:
                        self._etape(etat, job_id, "robot_lecture")
                        return

            thread_minuteur = threading.Thread(target=minuteur, daemon=True)
            thread_minuteur.start()
            try:
                resultat = subprocess.run(
                    cmd, capture_output=True, text=True,
                    timeout=TIMEOUT_SOUS_PROCESSUS_S, cwd=str(self.racine_projet))
            finally:
                arret_minuteur.set()
            detail = ((resultat.stdout or "") + "\n" + (resultat.stderr or "")).strip()
            detail = detail[-800:] if detail else ""
            if resultat.returncode == CODE_ROBOT_OUVERT:
                self._echec(etat, job_id, "robot_deja_ouvert",
                            "Code retour extracteur : 3")
                return
            if resultat.returncode == CODE_ORIGINAL_MODIFIE:
                self._echec(etat, job_id, "original_modifie",
                            "Code retour extracteur : 2")
                return
            if resultat.returncode != CODE_SUCCES:
                self._echec(etat, job_id, "extraction_echouee", detail)
                return
            try:
                modele = json.loads(sortie.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                self._echec(etat, job_id, "extraction_echouee",
                            f"Modèle JSON illisible : {exc}")
                return
            self._etape(etat, job_id, "robot_ferme")
            self._etape(etat, job_id, "verification_original")
            # Normalisation couche web (§11.4) : l'extracteur écrit
            # sha256_original, le rapport lit sha256.
            if "sha256_original" in modele:
                modele["sha256"] = modele.pop("sha256_original")
            # Le nom d'origine est celui uploadé, pas "upload.rtd".
            modele["fichier_source"] = nom_origine
            from .session import modele_resume, parametres_manquants
            resume = modele_resume(modele)
            with etat.lock:
                etat.charger_modele(modele, fichier_source=nom_origine)
            nb_n = modele.get("nb_noeuds")
            nb_b = modele.get("nb_barres")
            message = (f"Extraction réussie : {nb_n} nœuds, {nb_b} barres."
                       if nb_n is not None and nb_b is not None else
                       "Extraction réussie.")
            self._maj_job(etat, job_id, statut="termine", etape="termine",
                          progression=100, message=message,
                          modele_resume=resume,
                          parametres_manquants=parametres_manquants(modele))
        except subprocess.TimeoutExpired:
            self._echec(etat, job_id, "extraction_timeout",
                        f"Sous-processus tué après {TIMEOUT_SOUS_PROCESSUS_S} s")
        except FileNotFoundError as exc:
            self._echec(etat, job_id, "robot_indisponible", str(exc))
        except OSError as exc:
            self._echec(etat, job_id, "robot_indisponible", str(exc))
        finally:
            with self._verrou:
                self._actif = False
            # La copie uploadée n'est plus utile une fois le modèle lu :
            # son dossier temporaire est supprimé (le modèle est en session).
            shutil.rmtree(chemin_upload.parent, ignore_errors=True)

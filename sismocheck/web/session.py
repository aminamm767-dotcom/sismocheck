"""État en mémoire de l'application web SismoCheck (v0.3).

Un seul diagnostic à la fois, aucune base de données : l'état vit dans un
objet ``Etat`` créé par la factory Flask (un par application). Deux onglets
ouverts partagent le même état — c'est accepté et documenté (application
locale, mono-poste). Un redémarrage du serveur perd l'état : il faut
réimporter (10 secondes pour un .json).
"""
from __future__ import annotations

import threading
from datetime import date

# Clés RPS à saisir, dans l'ordre fixe utilisé partout (état, UI, tests).
PARAMETRES_RPS = ("zone_acceleration", "zone_vitesse", "classe_batiment", "site")

# Étapes de la machine à états (BACKEND_PLAN_v0.3.md §3.1).
ETAPES = ("aucun_modele", "import_en_cours", "modele_charge",
          "diagnostic_pret", "rapport_pret")

# Champs du résumé de modèle (BACKEND_PLAN_v0.3.md §2.2). Tous à None si
# absents du modèle — jamais inventés.
CHAMPS_RESUME = ("fichier_source", "nb_noeuds", "nb_barres", "longueur_m",
                 "largeur_m", "hauteur_totale_m", "nb_niveaux",
                 "surface_totale_m2", "cas_sismique", "cas_de_charges",
                 "extraction_avertissements")


def modele_resume(modele: dict | None) -> dict | None:
    """Résumé affichable d'un modèle (ou None si aucun modèle)."""
    if modele is None:
        return None
    resume = {champ: modele.get(champ) for champ in CHAMPS_RESUME}
    # nb_niveaux se déduit des niveaux si la clé est absente.
    if resume["nb_niveaux"] is None and isinstance(modele.get("niveaux"), list):
        resume["nb_niveaux"] = len(modele["niveaux"])
    if resume["extraction_avertissements"] is None:
        resume["extraction_avertissements"] = []
    return resume


def parametres_manquants(modele: dict | None) -> list[str]:
    """Clés RPS encore à None dans le modèle complété (ordre fixe)."""
    if modele is None:
        return list(PARAMETRES_RPS)
    return [k for k in PARAMETRES_RPS if modele.get(k) is None]


class Etat:
    """État global d'une instance de l'application (protégé par un verrou)."""

    def __init__(self):
        self.lock = threading.RLock()
        self.reset()

    def reset(self):
        """Retour à l'état initial (POST /api/nouveau)."""
        with self.lock:
            self.modele: dict | None = None          # modèle brut importé
            self.modele_complet: dict | None = None  # modèle + paramètres saisis
            self.diagnostic: dict | None = None     # diagnostic sérialisé
            self.cout: dict | None = None           # coût sérialisé
            self.etape: str = "aucun_modele"
            self.job: dict | None = None            # dernier job d'extraction
            self.fichier_source: str | None = None
            self.date_import: str | None = None
            self.rapport_genere: bool = False

    def charger_modele(self, modele: dict, fichier_source: str | None = None):
        """Stocker un nouveau modèle ; efface diagnostic et coût (ils ne
        correspondent plus au modèle). L'étape devient modele_charge."""
        with self.lock:
            self.modele = modele
            self.modele_complet = dict(modele)
            self.diagnostic = None
            self.cout = None
            self.etape = "modele_charge"
            self.fichier_source = fichier_source or modele.get("fichier_source")
            self.date_import = date.today().isoformat()
            self.rapport_genere = False

    def set_diagnostic(self, diagnostic: dict, cout: dict):
        with self.lock:
            self.diagnostic = diagnostic
            self.cout = cout
            self.etape = "diagnostic_pret"
            self.rapport_genere = False

    def marquer_rapport_genere(self):
        with self.lock:
            self.rapport_genere = True
            self.etape = "rapport_pret"

    def etat_dict(self) -> dict:
        """État complet, format GET /api/etat (BACKEND_PLAN_v0.3.md §2.2)."""
        with self.lock:
            modele = self.modele_complet if self.modele_complet is not None else self.modele
            return {
                "etape": self.etape,
                "modele": modele,
                "modele_resume": modele_resume(modele),
                "parametres_manquants": parametres_manquants(modele),
                "diagnostic": self.diagnostic,
                "cout": self.cout,
                "job_extraction": self.job,
            }

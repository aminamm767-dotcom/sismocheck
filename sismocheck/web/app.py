"""Application web SismoCheck v0.3 — Flask, localhost uniquement.

Point d'entrée : ``python -m sismocheck.web.app`` (ou ``lancer.bat``).
Le web ne fait qu'appeler le moteur (diagnostic.py, cout.py, rapport.py,
extracteur_robot.py) — aucun chiffre, seuil ou prix ne change ici.
Interface en français. Aucune donnée ne quitte la machine.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

from flask import (Flask, flash, jsonify, redirect, render_template,
                   request, send_file, url_for)

from ..cout import estimer
from ..diagnostic import diagnostiquer
from ..rapport import generer_rapport
from .extraction import (ExtractionEnCours, GestionnaireExtraction,
                         extraction_disponible)
from .serialisation import (couleur_anneau, cout_to_dict, diagnostic_to_dict,
                            fmt_entier_fr, fmt_fr, kpi_affichage,
                            parametres_affichage, recommandations_affichage)
from .session import Etat, modele_resume, parametres_manquants
from .validation import appliquer_parametres, valider_modele, valider_parametres

HOST = "127.0.0.1"
PORT = 5000
TAILLE_MAX_UPLOAD = 100 * 1024 * 1024  # 100 Mo
SIGNATURE_OLE = b"\xd0\xcf\x11\xe0"

RACINE_PROJET = Path(__file__).resolve().parents[2]
EXEMPLES = {
    "conforme": RACINE_PROJET / "exemples" / "modele_conforme.json",
    "irregulier": RACINE_PROJET / "exemples" / "modele_irregulier.json",
    "etude": RACINE_PROJET / "exemples" / "modele_etude_partiel.json",
}

MESSAGES_ERREUR = {
    "fichier_manquant": "Aucun fichier reçu. Choisissez un fichier .rtd ou .json.",
    "extension_refusee": "Seuls les fichiers .rtd (Robot) et .json (modèle) sont acceptés.",
    "json_illisible": "Le fichier .json est illisible (JSON invalide). Vérifiez le fichier.",
    "modele_invalide": "Le modèle contient des champs invalides : {champs}. Corrigez-les et réessayez.",
    "parametre_invalide": "Paramètre invalide : {champ} = {valeur} ({attendu}).",
    "fichier_corrompu": "Ce fichier n'est pas un fichier Robot .rtd valide (en-tête incorrect).",
    "exemple_inconnu": "Exemple inconnu. Choisissez : conforme, irrégulier, etude.",
    "job_inconnu": "Suivi d'extraction inconnu (job expiré ou inexistant). Relancez l'import.",
    "aucun_modele": "Chargez d'abord un modèle .json (un .rtd doit être extrait avant).",
    "aucun_diagnostic": "Lancez d'abord le diagnostic.",
    "extraction_en_cours": "Une extraction est déjà en cours. Attendez sa fin avant d'en lancer une autre.",
    "fichier_trop_gros": "Fichier trop volumineux (limite 100 Mo).",
    "rapport_incomplet": "Le modèle de rapport contient un champ non rempli. Signalez-le — c'est un bug, pas une erreur de saisie.",
    "extraction_non_disponible": "Extraction Robot : Windows uniquement. Sur ce poste, utilisez un modèle .json ou un exemple.",
    "erreur_interne": "Erreur interne. Réessayez ; si le problème persiste, relancez l'application.",
    "ressource_inconnue": "Ressource inconnue.",
}


def _erreur(code: str, http: int, **format_kwargs):
    message = MESSAGES_ERREUR.get(code, MESSAGES_ERREUR["erreur_interne"])
    try:
        message = message.format(**format_kwargs)
    except (KeyError, IndexError):
        pass
    erreur = {"code": code, "message": message}
    if format_kwargs.get("details"):
        erreur["details"] = str(format_kwargs["details"])[:800]
    return jsonify({"ok": False, "erreur": erreur}), http


def create_app(config=None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config["MAX_CONTENT_LENGTH"] = TAILLE_MAX_UPLOAD
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = False
    app.secret_key = "sismocheck-local-seulement"  # localhost, aucune donnée sensible
    if config:
        app.config.update(config)

    etat = Etat()
    gestionnaire = GestionnaireExtraction(RACINE_PROJET)
    app.extensions["sismocheck_etat"] = etat
    app.extensions["sismocheck_extraction"] = gestionnaire

    @app.after_request
    def _en_tetes_securite(reponse):
        reponse.headers["X-Content-Type-Options"] = "nosniff"
        reponse.headers["X-Frame-Options"] = "DENY"
        return reponse

    @app.errorhandler(413)
    def _trop_gros(exc):
        return _erreur("fichier_trop_gros", 413)

    @app.errorhandler(404)
    def _introuvable(exc):
        if request.path.startswith("/api/"):
            return _erreur("ressource_inconnue", 404)
        return exc, 404

    # -- Pages ------------------------------------------------------------
    @app.get("/")
    def accueil():
        return render_template("accueil.html", page="accueil", etat=etat.etat_dict())

    @app.get("/import")
    def import_page():
        return render_template("import.html", page="import", etat=etat.etat_dict())

    @app.get("/parametres")
    def parametres():
        return render_template("parametres.html", page="parametres",
                               etat=etat.etat_dict())

    @app.get("/resultats")
    def resultats():
        with etat.lock:
            diagnostic, cout = etat.diagnostic, etat.cout
            modele = etat.modele_complet
        if diagnostic is None or modele is None:
            flash("Lancez d'abord le diagnostic.")
            return redirect(url_for("parametres"))
        score = diagnostic["score_risque"]
        circonference = 2 * 3.141592653589793 * 80
        return render_template(
            "resultats.html", page="resultats",
            diagnostic=diagnostic, cout=cout, modele=modele,
            kpi=kpi_affichage(modele, _diagnostic_objet(diagnostic)),
            params_texte=parametres_affichage(modele),
            recos=recommandations_affichage(diagnostic["recommandations"]),
            couleur_anneau=couleur_anneau(score),
            decalage_anneau=circonference * (1 - score / 100),
            circonference=circonference,
            fmt_fr=fmt_fr, fmt_entier_fr=fmt_entier_fr)

    @app.get("/rapport")
    def rapport():
        with etat.lock:
            diagnostic, cout = etat.diagnostic, etat.cout
            modele = etat.modele_complet
        if diagnostic is None or modele is None:
            flash("Lancez d'abord le diagnostic.")
            return redirect(url_for("parametres"))
        return render_template(
            "rapport.html", page="rapport",
            diagnostic=diagnostic, cout=cout, modele=modele,
            params_texte=parametres_affichage(modele),
            date_rapport=date.today().isoformat(),
            nom_fichier=_nom_fichier("sismocheck_rapport", "pdf"),
            fmt_fr=fmt_fr, fmt_entier_fr=fmt_entier_fr)

    # -- API : état --------------------------------------------------------
    @app.get("/api/etat")
    def api_etat():
        return jsonify(etat.etat_dict())

    # -- API : import ------------------------------------------------------
    @app.post("/api/import")
    def api_import():
        fichier = request.files.get("fichier")
        if fichier is None or not fichier.filename:
            return _erreur("fichier_manquant", 400)
        nom = Path(fichier.filename).name
        extension = Path(nom).suffix.lower()
        if extension not in (".rtd", ".json"):
            return _erreur("extension_refusee", 400)
        if extension == ".json":
            return _import_json(fichier, nom)
        return _import_rtd(fichier, nom)

    def _import_json(fichier, nom):
        try:
            contenu = fichier.read()
        except OSError:
            return _erreur("json_illisible", 400)
        if contenu[:4] == SIGNATURE_OLE:
            return _erreur("json_illisible", 400)
        try:
            modele = json.loads(contenu.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return _erreur("json_illisible", 400)
        if not isinstance(modele, dict):
            return _erreur("json_illisible", 400)
        fautifs = valider_modele(modele)
        if fautifs:
            return _erreur("modele_invalide", 400, champs=", ".join(fautifs))
        _normaliser_modele(modele)
        modele["fichier_source"] = nom
        gestionnaire.nettoyer()
        with etat.lock:
            etat.charger_modele(modele, fichier_source=nom)
        return jsonify({
            "ok": True, "type": "json",
            "modele_resume": modele_resume(etat.modele_complet),
            "parametres_manquants": parametres_manquants(etat.modele_complet),
            "avertissements": list(modele.get("extraction_avertissements") or []),
        })

    def _import_rtd(fichier, nom):
        # Lecture en streaming par blocs de 1 Mo (jamais tout en mémoire).
        dossier = Path(tempfile.mkdtemp(prefix="sismocheck_web_upload_"))
        chemin_upload = dossier / "upload.rtd"
        try:
            with chemin_upload.open("wb") as sortie:
                premier = fichier.read(4)
                if premier != SIGNATURE_OLE:
                    shutil.rmtree(dossier, ignore_errors=True)
                    return _erreur("fichier_corrompu", 400)
                sortie.write(premier)
                while True:
                    bloc = fichier.read(1024 * 1024)
                    if not bloc:
                        break
                    sortie.write(bloc)
        except OSError:
            shutil.rmtree(dossier, ignore_errors=True)
            return _erreur("erreur_interne", 500)
        if not extraction_disponible():
            shutil.rmtree(dossier, ignore_errors=True)
            return _erreur("extraction_non_disponible", 501)
        if gestionnaire.job_actif():
            return _erreur("extraction_en_cours", 409)
        gestionnaire.nettoyer()
        try:
            job_id = gestionnaire.demarrer(etat, chemin_upload, nom)
        except ExtractionEnCours:
            return _erreur("extraction_en_cours", 409)
        return jsonify({"ok": True, "type": "rtd", "job_id": job_id,
                        "statut": "en_cours",
                        "message": "Extraction Robot en cours…"}), 202

    # -- API : exemples ----------------------------------------------------
    @app.post("/api/exemples/<nom>")
    def api_exemple(nom):
        chemin = EXEMPLES.get(nom)
        if chemin is None:
            return _erreur("exemple_inconnu", 404)
        try:
            modele = json.loads(chemin.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return _erreur("erreur_interne", 500)
        _normaliser_modele(modele)
        gestionnaire.nettoyer()
        with etat.lock:
            etat.charger_modele(modele)
        return jsonify({
            "ok": True, "type": "exemple", "nom": nom,
            "modele_resume": modele_resume(etat.modele_complet),
            "parametres_manquants": parametres_manquants(etat.modele_complet),
            "avertissements": list(modele.get("extraction_avertissements") or []),
        })

    # -- API : paramètres + diagnostic -------------------------------------
    @app.post("/api/parametres")
    def api_parametres():
        with etat.lock:
            if etat.modele_complet is None:
                return _erreur("aucun_modele", 409)
        donnees = request.get_json(silent=True)
        if donnees is None and request.data:
            return _erreur("parametre_invalide", 400, champ="(corps)",
                           valeur="(JSON invalide)", attendu="objet JSON")
        if donnees is None:
            donnees = {}
        if not isinstance(donnees, dict):
            return _erreur("parametre_invalide", 400, champ="(corps)",
                           valeur=str(donnees)[:50], attendu="objet JSON")
        valides, erreurs = valider_parametres(donnees)
        if erreurs:
            premiere = erreurs[0]
            return _erreur("parametre_invalide", 400, champ=premiere["champ"],
                           valeur=premiere["valeur"], attendu=premiere["attendu"])
        with etat.lock:
            appliques, ignores = appliquer_parametres(etat.modele_complet, valides)
            resume = modele_resume(etat.modele_complet)
            manquants = parametres_manquants(etat.modele_complet)
        return jsonify({"ok": True, "modele_resume": resume,
                        "parametres_manquants": manquants,
                        "champs_appliques": appliques,
                        "champs_ignores_deja_renseignes": ignores})

    @app.post("/api/diagnostiquer")
    def api_diagnostiquer():
        with etat.lock:
            if etat.modele_complet is None:
                return _erreur("aucun_modele", 409)
        donnees = request.get_json(silent=True) or {}
        params = donnees.get("parametres") if isinstance(donnees, dict) else None
        if params is not None:
            if not isinstance(params, dict):
                return _erreur("parametre_invalide", 400, champ="parametres",
                               valeur=str(params)[:50], attendu="objet JSON")
            valides, erreurs = valider_parametres(params)
            if erreurs:
                premiere = erreurs[0]
                return _erreur("parametre_invalide", 400, champ=premiere["champ"],
                               valeur=premiere["valeur"], attendu=premiere["attendu"])
            with etat.lock:
                appliquer_parametres(etat.modele_complet, valides)
        with etat.lock:
            modele = dict(etat.modele_complet)
        diagnostic = diagnostiquer(modele)
        cout = estimer(modele, diagnostic)
        diag_dict = diagnostic_to_dict(diagnostic)
        with etat.lock:
            etat.set_diagnostic(diag_dict, cout_to_dict(cout))
        reponse = dict(diag_dict)
        reponse["ok"] = True
        reponse["cout"] = cout_to_dict(cout)
        reponse["modele_resume"] = modele_resume(modele)
        return jsonify(reponse)

    # -- API : suivi d'extraction ------------------------------------------
    @app.get("/api/jobs/<job_id>")
    def api_job(job_id):
        job = gestionnaire.job(job_id)
        if job is None:
            # Un job peut aussi être celui de la session (terminé).
            with etat.lock:
                job_session = etat.job
            if job_session and job_session.get("job_id") == job_id:
                return jsonify(job_session)
            return _erreur("job_inconnu", 404)
        return jsonify(job)

    # -- API : reset ---------------------------------------------------------
    @app.post("/api/nouveau")
    def api_nouveau():
        gestionnaire.nettoyer()
        with etat.lock:
            etat.reset()
        return jsonify(etat.etat_dict())

    # -- API : exports -------------------------------------------------------
    @app.get("/api/rapport/pdf")
    def api_rapport_pdf():
        return _export_rapport("pdf")

    @app.get("/api/rapport/tex")
    def api_rapport_tex():
        return _export_rapport("tex")

    @app.get("/api/diagnostic.json")
    def api_diagnostic_json():
        with etat.lock:
            if etat.diagnostic is None or etat.modele_complet is None:
                return _erreur("aucun_diagnostic", 409)
            contenu = {
                "modele": etat.modele_complet,
                "resume": etat.diagnostic["resume"],
                "score": etat.diagnostic["score_risque"],
                "niveau": etat.diagnostic["niveau"],
                "criteres": etat.diagnostic["criteres"],
                "cout": etat.cout,
                "recommandations": etat.diagnostic["recommandations"],
            }
        return send_file(
            _fichier_temporaire_json(contenu),
            mimetype="application/json",
            as_attachment=True,
            download_name=_nom_fichier("sismocheck_diagnostic", "json"))

    def _export_rapport(genre):
        with etat.lock:
            if etat.diagnostic is None or etat.modele_complet is None:
                return _erreur("aucun_diagnostic", 409)
            modele = dict(etat.modele_complet)
        horodatage = datetime.now().strftime("%Y-%m-%d_%H%M")
        try:
            with tempfile.TemporaryDirectory(prefix="sismocheck_rapport_") as tmp:
                chemin_pdf = Path(tmp) / "rapport.pdf"
                resultat = generer_rapport(modele, chemin_pdf,
                                           date_rapport=date.today().isoformat())
                if genre == "pdf":
                    donnees = Path(resultat["pdf"]).read_bytes()
                    mimetype, nom = "application/pdf", _nom_fichier("sismocheck_rapport", "pdf", horodatage)
                else:
                    donnees = Path(resultat["tex"]).read_bytes()
                    mimetype, nom = "text/plain; charset=utf-8", _nom_fichier("sismocheck_rapport", "tex", horodatage)
        except ValueError:
            return _erreur("rapport_incomplet", 500)
        except Exception:  # noqa: BLE001 - jamais de traceback exposé
            return _erreur("erreur_interne", 500)
        with etat.lock:
            etat.marquer_rapport_genere()
        return send_file(_fichier_temporaire_octets(donnees),
                         mimetype=mimetype, as_attachment=True, download_name=nom)

    return app


def _nom_fichier(base: str, extension: str, horodatage: str | None = None) -> str:
    horodatage = horodatage or datetime.now().strftime("%Y-%m-%d_%H%M")
    return f"{base}_{horodatage}.{extension}"


def _fichier_temporaire_octets(donnees: bytes):
    import io
    return io.BytesIO(donnees)


def _fichier_temporaire_json(contenu: dict):
    import io
    return io.BytesIO(json.dumps(contenu, indent=2, ensure_ascii=False).encode("utf-8"))


def _normaliser_modele(modele: dict):
    """Normalisation couche web (§11.4) : sha256_original -> sha256."""
    if "sha256_original" in modele:
        modele["sha256"] = modele.pop("sha256_original")


def _diagnostic_objet(diagnostic_dict: dict):
    """Reconstitue un objet Diagnostic minimal (facteur_D, période, V_RPS)
    pour les helpers d'affichage — sans recalculer le moteur."""
    from ..diagnostic import Diagnostic
    diag = Diagnostic()
    diag.facteur_D = diagnostic_dict.get("facteur_D")
    diag.periode_calculee_s = diagnostic_dict.get("periode_calculee_s")
    diag.effort_tranchant_rps_kN = diagnostic_dict.get("effort_tranchant_rps_kN")
    return diag


if __name__ == "__main__":
    create_app().run(host=HOST, port=PORT, threaded=True,
                     use_reloader=False, debug=False)

# SismoCheck v0.3 — Plan backend & UX (détaillé, exécutable)

**Statut :** plan uniquement — aucun code d'application n'est écrit ici.
**Référence :** `PLAN_WEB_v0.3.md` (plan général approuvé, sections 4–6 détaillées ici).
**Version cible :** v0.3 — migration Tkinter → Flask, localhost uniquement.
**Langue de l'interface :** français uniquement.
**Règle d'or (non négociable) :** le moteur ne change pas. `diagnostic.py`,
`cout.py`, `rapport.py`, `extracteur_robot.py` ne sont **pas modifiés** en v0.3
(sauf §11.3, point explicite, à décider). Aucun chiffre, seuil, formule ou
prix ne change. Aucune valeur par défaut pour Za / Zv / classe / site.
Une donnée manquante reste « non vérifiable ». Les prix restent des
fourchettes [HYPOTHÈSE à valider].

---

## 0. Ce que le lecteur doit avoir lu avant de coder

| Fichier | Ce qu'il impose au backend |
|---|---|
| `sismocheck/app_tk.py` (157 lignes) | Le parcours de référence : import `.json` / `.rtd` → compléter Za/Zv/classe/site **seulement là où la valeur est `None`** → `diagnostiquer(m)` → `estimer(m, d)` → export JSON / PDF+TeX. Le web doit reproduire ce parcours à l'identique, pas l'améliorer en douce. |
| `sismocheck/diagnostic.py` | `diagnostiquer(modele: dict) -> Diagnostic`. `Diagnostic` : `criteres` (liste de `Critere`), `score_risque` (int 0–100), `niveau` (str), `recommandations` (liste str), `facteur_D`, `periode_calculee_s`, `effort_tranchant_rps_kN` (float ou `None`). `Critere` : `code`, `nom`, `statut`, `detail`, `source`, `confiance`. Statuts : `conforme`, `non conforme`, `non vérifiable`, `renseigné`, `hors domaine`. `resume()` retourne les 5 compteurs. Critères R1, R2, R3, R4a, R4b, R5, R5b, R6, R7, R8, R9, R10, R11 (13 lignes). |
| `sismocheck/cout.py` | `estimer(modele, diagnostic) -> dict` : `total_bas_DH` (int), `total_haut_DH` (int), `postes` (liste de `{poste, quantite, unite, bas_DH, haut_DH}`), `note` (str). Si 0 non-conformité : totaux 0, `postes` vide, note « non évaluable » s'il reste des critères non vérifiables. |
| `sismocheck/rapport.py` | `generer_rapport(modele, chemin_pdf, chemin_tex=None, date_rapport=None) -> {"pdf": Path, "tex": Path, "score": int, "niveau": str}`. **Il recalcule lui-même** diagnostic + coût depuis `modele` : le backend doit donc lui passer le **modèle complété** (avec les paramètres saisis), pas le modèle brut extrait. `remplir_tex(...)` lève `ValueError` si un `<<...>>` subsiste. Le PDF est généré par fpdf2 (Times, noir et blanc, A4). |
| `sismocheck/extracteur_robot.py` | CLI : `python -m sismocheck.extracteur_robot fichier.rtd -o modele.json [--calcul] [--dll CHEMIN] [--timeout 120]`. Codes retour : **0** succès, **1** échec d'extraction, **2** l'original a changé (erreur de sécurité), **3** Robot déjà ouvert. Windows uniquement (`RuntimeError` sinon). Fonctions réutilisables : `sha256()`, `empreinte()`, `preparer_copie()`, `verifier_original()`, `pids_robot()`. |
| `exemples/*.json` | `modele_conforme.json` (score attendu **4/100**), `modele_irregulier.json` (score attendu **54/100**, coût 113 200–238 600 DH), `modele_etude_partiel.json` (modèle incomplet, beaucoup de `null`, score 34/100). Ce sont les données de démo et de test. |
| `DOSSIER_PHASES.md` | Périmètre V1 (R+1 à R+4, BA, portiques/voiles, H ≤ 60 m, T ≤ 2 s), règles de sécurité (phase 2), limites honnêtes (période modale non lue, saillies non calculables, prix = hypothèses). |

**Dépendance nouvelle :** `Flask>=3.0` à ajouter dans `requirements.txt`
(Flask tire Werkzeug). Rien d'autre. Pas de Flask-WTF, pas de base de données,
pas de Node, pas de CDN.

---

## 1. Arborescence exacte (nouveaux fichiers uniquement)

```
projet/
├── requirements.txt              # MODIFIÉ : + Flask>=3.0 (1 ligne)
├── lancer.bat                    # NOUVEAU : Windows, double-clic (voir §7)
├── lancer.sh                     # NOUVEAU : Linux/Mac (moteur + exemples, sans Robot)
├── sismocheck/
│   ├── diagnostic.py             # INCHANGÉ
│   ├── cout.py                   # INCHANGÉ
│   ├── rapport.py                # INCHANGÉ
│   ├── extracteur_robot.py       # INCHANGÉ
│   ├── app_tk.py                 # INCHANGÉ, marqué déprécié (docstring + README)
│   └── web/                      # NOUVEAU paquet (existe déjà : ne contient
│       │                         #   pour l'instant que static/img/logo.png,
│       │                         #   posé par le designer UI en parallèle)
│       ├── __init__.py           # NOUVEAU : vide (paquet Python)
│       ├── app.py                # NOUVEAU : factory create_app() + point d'entrée
│       ├── session.py            # NOUVEAU : état en mémoire (voir §5)
│       ├── extraction.py         # NOUVEAU : job d'extraction .rtd (voir §4)
│       ├── validation.py         # NOUVEAU : validation modèle JSON + paramètres
│       ├── serialisation.py      # NOUVEAU : Diagnostic/Critere/cout -> dict JSON
│       ├── templates/
│       │   ├── base.html         # NOUVEAU : squelette, nav, stepper, toasts
│       │   ├── accueil.html      # NOUVEAU : écran 1
│       │   ├── import.html       # NOUVEAU : écran 2 (drag & drop, progression)
│       │   ├── parametres.html   # NOUVEAU : écran 3
│       │   ├── resultats.html    # NOUVEAU : écran 4
│       │   └── rapport.html      # NOUVEAU : écran 5
│       └── static/
│           ├── css/
│           │   └── style.css     # Thème clair (propriété du designer UI)
│           ├── js/
│           │   └── app.js        # NOUVEAU : drag & drop, polling, filtres, toasts
│           └── img/
│               └── logo.png      # DÉJÀ PRÉSENT (designer UI) — ne pas déplacer
└── tests/
    ├── test_diagnostic.py        # INCHANGÉ (doit rester vert)
    ├── test_securite.py          # INCHANGÉ
    ├── test_extracteur.py        # INCHANGÉ
    ├── test_rapport.py           # INCHANGÉ
    └── test_web.py               # NOUVEAU : voir §8 (liste exhaustive des cas)
```

**Règles d'arborescence :**

- Aucun fichier sous `sismocheck/web/` ne doit importer `app_tk.py`.
- Le moteur ne doit jamais importer `sismocheck.web` (dépendance à sens unique :
  web → moteur, jamais l'inverse).
- Les templates ne contiennent aucune logique de calcul : ils affichent
  uniquement les valeurs déjà calculées par le backend. Tout nombre affiché
  vient d'une réponse JSON ou d'un contexte Jinja fourni par une route.
- `lancer.bat` / `lancer.sh` sont les seuls nouveaux fichiers à la racine.

---

## 2. Contrat d'API — routes et formats exacts

Base : `http://127.0.0.1:5000`. Toutes les réponses JSON sont en UTF-8,
`Content-Type: application/json; charset=utf-8`. Toutes les erreurs suivent
le même format (voir §2.8). Les nombres utilisent le point décimal en JSON ;
l'affichage français (virgule, espaces) est fait côté template/JS uniquement.

### 2.1 Pages (HTML, Jinja)

| Méthode | Chemin | Rôle | Redirection si état insuffisant |
|---|---|---|---|
| GET | `/` | Accueil (écran 1) | — |
| GET | `/import` | Import (écran 2) | — |
| GET | `/parametres` | Paramètres RPS (écran 3) | Si aucun modèle : bannière « Importez d'abord un modèle » + bouton vers `/import` ; la page s'affiche quand même (les champs sont désactivés). |
| GET | `/resultats` | Résultats (écran 4) | Si aucun diagnostic : redirection vers `/parametres` avec message flash. |
| GET | `/rapport` | Rapport (écran 5) | Si aucun diagnostic : redirection vers `/parametres` avec message flash. |

Les pages `/resultats` et `/rapport` sont rendues côté serveur à partir de
l'état de session (§5) : pas de re-calcul au rendu, pas de second appel
au moteur. Si l'état a été réinitialisé (redémarrage serveur), ces pages
redirigent proprement au lieu de planter.

### 2.2 `GET /api/etat` — état complet de la session

**Requête :** aucune.
**Réponse 200 :**
```json
{
  "etape": "aucun_modele",
  "modele": null,
  "modele_resume": null,
  "parametres_manquants": ["zone_vitesse", "zone_acceleration", "classe_batiment", "site"],
  "diagnostic": null,
  "cout": null,
  "job_extraction": null
}
```
- `etape` : voir machine à états (§3). Valeurs : `aucun_modele`,
  `import_en_cours`, `modele_charge`, `diagnostic_pret`, `rapport_pret`.
- `modele` : le modèle JSON complet (tel qu'importé puis complété), ou `null`.
- `modele_resume` : `{fichier_source, nb_noeuds, nb_barres, longueur_m,
  largeur_m, hauteur_totale_m, nb_niveaux, surface_totale_m2, cas_sismique,
  extraction_avertissements}` (tous `null` si absents — jamais inventés).
- `parametres_manquants` : liste des clés RPS encore à `None` parmi
  `zone_acceleration`, `zone_vitesse`, `classe_batiment`, `site`
  (ordre fixe, celui-ci).
- `diagnostic` / `cout` : mêmes formes que §2.5, ou `null`.
- `job_extraction` : état du dernier job (§4.4), ou `null`.

Le frontend appelle `/api/etat` au chargement de chaque page pour mettre à
jour le stepper et activer/désactiver les boutons. C'est la **seule** source
de vérité côté client.

### 2.3 `POST /api/import` — import `.json` ou `.rtd`

**Requête :** `multipart/form-data`, un seul champ fichier :
`fichier` (obligatoire). Optionnel : champ texte `source` = `exemple`
(réservé à l'usage interne, voir §2.4 — ne pas exposer de champ libre).

**Validation (dans cet ordre, première erreur rencontrée = réponse) :**

1. Pas de champ `fichier` ou fichier vide → 400 `fichier_manquant`.
2. Extension autre que `.rtd` / `.json` (insensible à la casse) → 400
   `extension_refusee`.
3. Taille > 100 Mo → 413 `fichier_trop_gros`.
4. `.json` : contenu illisible (JSON invalide, ou racine non-objet) → 400
   `json_illisible`. Les clés inconnues sont **tolérées** (le moteur fait
   des `.get()`) ; les types invalides pour les champs connus sont rejetés
   (voir §6.2, tableau de validation) → 400 `modele_invalide` avec la liste
   des champs fautifs.
5. `.json` : signature OLE (octets `D0 CF 11 E0`) détectée dans un fichier
   nommé `.json` → 400 `json_illisible` (message : « ce fichier ressemble
   à un .rtd, renommez-le en .rtd »).
6. `.rtd` : les 4 premiers octets ne sont pas la signature OLE
   `D0 CF 11 E0` → 400 `fichier_corrompu` (message : « ce n'est pas un
   fichier Robot .rtd valide »). Un `.rtd` corrompu au-delà de l'en-tête
   n'est détecté qu'à l'extraction (§4).
7. Une extraction est déjà en cours → 409 `extraction_en_cours`.

**Réponse 200 (`.json`, synchrone) :**
```json
{
  "ok": true,
  "type": "json",
  "modele_resume": { "...": "voir §2.2" },
  "parametres_manquants": ["zone_vitesse", "zone_acceleration", "classe_batiment", "site"],
  "avertissements": []
}
```
Le modèle est stocké en session, l'étape devient `modele_charge`.
`avertissements` : liste (vide pour un `.json` sauf si le fichier contient
des clés manifestement hors périmètre — ne rien inventer, laisser vide en v0.3).

**Réponse 202 (`.rtd`, asynchrone — job créé) :**
```json
{
  "ok": true,
  "type": "rtd",
  "job_id": "9f2c1a7e-4b5d-4a1e-8c3d-1a2b3c4d5e6f",
  "statut": "en_cours",
  "message": "Extraction Robot en cours…"
}
```
Le client poll ensuite `GET /api/jobs/<job_id>` (§2.6). L'étape devient
`import_en_cours`. Le modèle précédent (s'il existait) est **conservé**
jusqu'à la réussite du nouveau job — un échec d'extraction ne détruit pas
le diagnostic déjà affiché.

**Erreurs spécifiques `.rtd` :**
- Plateforme non-Windows → **501** `extraction_non_disponible`
  (« Extraction Robot : Windows uniquement. Utilisez un modèle .json ou un
  exemple. »). Le contrôle est fait **avant** d'écrire le fichier sur disque.
- Robot déjà ouvert → le job est créé puis passe immédiatement en `echec`
  (voir §4.5) ; la réponse initiale reste 202, c'est le polling qui révèle
  l'échec. Justification : la détection `pids_robot()` appartient à
  l'extracteur ; le endpoint ne duplique pas cette logique.

### 2.4 `POST /api/exemples/<nom>` — charger un exemple

**Requête :** aucune. `<nom>` ∈ `conforme`, `irregulier`, `etude`.
**Réponse 200 :** identique à l'import `.json` réussi (§2.3), avec
`"type": "exemple"` et `"nom": "<nom>"`.
**Erreur :** nom inconnu → 404 `exemple_inconnu`.
Les fichiers lus sont uniquement `exemples/modele_conforme.json`,
`modele_irregulier.json`, `modele_etude_partiel.json` — le paramètre `<nom>`
ne doit **jamais** être utilisé comme chemin (pas de `../`, pas d'extension
libre ; table de correspondance fixe dans le code).

### 2.5 `POST /api/parametres` puis `POST /api/diagnostiquer`

**`POST /api/parametres` — compléter le modèle (sans lancer le diagnostic).**
Corps JSON (tous les champs optionnels ; un champ absent = non modifié) :
```json
{
  "zone_acceleration": 2,
  "zone_vitesse": 2,
  "classe_batiment": "III",
  "site": "S2",
  "periode_fondamentale_s": 0.45,
  "systeme_contreventement": "portiques",
  "ductilite": "ND2",
  "saillie_x_m": 2.0,
  "saillie_y_m": 1.0,
  "nb_poteaux_a_chemiser": 0,
  "surface_voiles_a_ajouter_m2": 0.0
}
```
**Règle de fusion (reproduit `app_tk.py` à l'identique, étendue aux champs
complémentaires) :** une valeur fournie ne remplit le modèle **que si la
valeur actuelle est `None`** (ou absente ; pour les deux quantités de travaux,
`None` ou `0` — voir §2.5.1). Une valeur déjà présente dans le modèle **gagne
toujours** : l'utilisateur ne peut pas écraser une valeur extraite de Robot
depuis cet écran. Pour modifier une valeur existante, il faut réimporter un
autre modèle (bouton « Nouveau diagnostic »). Cette règle est affichée dans
l'interface (« Les valeurs issues de Robot ne sont pas modifiables ici »).

**Validation :** chaque champ fourni est validé (types et domaines, §6.2).
Champ invalide → 400 `parametre_invalide` avec `{"champ": ..., "valeur": ...,
"attendu": ...}`. Aucun champ n'est complété si un seul est invalide
(atomicité : tout ou rien).

**Réponse 200 :**
```json
{
  "ok": true,
  "modele_resume": { "...": "voir §2.2" },
  "parametres_manquants": ["zone_vitesse"],
  "champs_appliques": ["zone_acceleration", "classe_batiment", "site"],
  "champs_ignores_deja_renseignes": ["zone_vitesse"]
}
```
`champs_ignores_deja_renseignes` liste les champs fournis mais déjà
renseignés dans le modèle (information, pas erreur — l'UI affiche une note
discrète, pas un toast d'erreur).

**Erreur :** aucun modèle chargé → 409 `aucun_modele`
(« Chargez d'abord un modèle .json ou un .rtd extrait. »).

#### 2.5.1 Champs complémentaires — pourquoi ils existent

| Champ | Pourquoi en v0.3 | Valeur si absent |
|---|---|---|
| `periode_fondamentale_s` | La période modale n'est **pas** lue par l'extracteur (RobotOM non validé). L'utilisateur la lit dans Robot et la saisit. Sans elle, le moteur estime T par §6.3 si le système est connu, sinon R4b est « non vérifiable ». | `null` |
| `systeme_contreventement`, `ductilite` | Nécessaires à K (tableau 3.3) et à l'estimation de T. L'extracteur les laisse à `null`. | `null` |
| `saillie_x_m`, `saillie_y_m` | Non calculables depuis la boîte englobante (l'extracteur les laisse à `null`, jamais 0). À saisir depuis le plan. Sans elles, R5 est « non vérifiable ». | `null` |
| `nb_poteaux_a_chemiser`, `surface_voiles_a_ajouter_m2` | `cout.py` ne chiffre le chemisage et les voiles **que** si ces quantités sont fournies — Robot ne les fournit pas. Sans elles, le coût ne contient que l'étude complète (10 000–25 000 DH) quand il y a des non-conformités. L'UI les présente comme « quantités estimées par l'utilisateur (à confirmer) », jamais pré-remplies avec autre chose que 0. | `0` |

**`POST /api/diagnostiquer` — lancer le diagnostic.**
Corps : vide (le modèle en session est utilisé, déjà complété par
`/api/parametres`). Les paramètres peuvent aussi être envoyés **dans le même
appel** sous la clé `parametres` (même format et mêmes règles que §2.5) :
le backend applique d'abord les paramètres, puis diagnostique — c'est le
parcours en un clic de l'écran 3 (« Lancer le diagnostic »).

**Réponse 200 :**
```json
{
  "ok": true,
  "score_risque": 4,
  "niveau": "Risque faible, mais incomplet",
  "resume": {"conformes": 9, "non_conformes": 0, "non_verifiables": 1, "renseignes": 3, "hors_domaine": 0},
  "facteur_D": 2.02,
  "periode_calculee_s": 0.45,
  "effort_tranchant_rps_kN": 409,
  "criteres": [
    {"code": "R1", "nom": "Zone sismique / coefficient de vitesse υ", "statut": "renseigné",
     "detail": "Zv = 2, υ = 0.1 m/s ; Za = 2 (Amax/g = 0.1). …", "source": "RPS 2011, Tableau 5.1, zonage par commune",
     "confiance": "FAIT"}
  ],
  "cout": {
    "total_bas_DH": 0, "total_haut_DH": 0, "postes": [],
    "note": "Aucune non-conformité détectée, mais 1 critère(s) non vérifiable(s) : coût non évaluable tant que le modèle n'est pas complété."
  },
  "recommandations": ["Compléter : Excentricité masse/rigidité — …", "Pré-diagnostic indicatif uniquement : …"],
  "modele_resume": { "...": "voir §2.2" }
}
```
- `criteres` : sérialisation exacte des objets `Critere` (mêmes 6 champs,
  mêmes valeurs, mêmes chaînes — **aucune reformulation** côté backend).
- `facteur_D`, `periode_calculee_s`, `effort_tranchant_rps_kN` : `null` si
  non calculables (données manquantes) — jamais 0.
- Le diagnostic est stocké en session ; l'étape devient `diagnostic_pret`.
- Relancer le diagnostic avec les mêmes entrées donne le même résultat
  (idempotent, moteur pur).
- **Valeurs de référence (tests) :** exemple conforme → `score_risque` 4,
  `niveau` « Risque faible, mais incomplet », 9 conformes / 0 non conformes /
  1 non vérifiable / 3 renseignés. Exemple irrégulier → 54, « Risque modéré »,
  4 / 5 / 1 / 3, coût 113 200–238 600 DH.

**Erreur :** aucun modèle chargé → 409 `aucun_modele`.

### 2.6 `GET /api/jobs/<job_id>` — suivi d'une extraction

**Réponse 200 (en cours) :**
```json
{"job_id": "…", "statut": "en_cours", "etape": "robot_lecture",
 "progression": 60, "message": "Lecture du modèle dans Robot…", "erreur": null, "modele_resume": null}
```
**Réponse 200 (terminé) :**
```json
{"job_id": "…", "statut": "termine", "etape": "termine", "progression": 100,
 "message": "Extraction réussie : 54 nœuds, 12 barres.",
 "erreur": null, "modele_resume": { "...": "voir §2.2" },
 "parametres_manquants": ["zone_vitesse", "zone_acceleration", "classe_batiment", "site"]}
```
**Réponse 200 (échec) :** `"statut": "echec"`, `"erreur": {"code": "robot_deja_ouvert",
"message": "…"}`, `modele_resume: null`. Le modèle précédent en session est
conservé (voir §2.3).
**Erreur :** job inconnu → 404 `job_inconnu`.
Polling côté client : toutes les 2 s, arrêt dès `termine` ou `echec`,
abandon après 200 s (le job, lui, est tué à 180 s, voir §4.5).

`etape` (valeurs fixes, affichées telles quelles) : `upload`,
`copie_verifiee`, `robot_ouvert`, `robot_lecture`, `robot_ferme`,
`verification_original`, `termine`, `echec`.
`progression` : 0–100, valeurs fixes par étape (voir §4.4) — ce n'est pas
une mesure réelle d'avancement Robot (impossible, voir §11.1).

### 2.7 Exports

| Méthode | Chemin | Réponse | Erreur si pas de diagnostic |
|---|---|---|---|
| GET | `/api/rapport/pdf` | `application/pdf`, `Content-Disposition: attachment; filename="sismocheck_rapport_2026-12-09_1430.pdf"` | 409 `aucun_diagnostic` |
| GET | `/api/rapport/tex` | `text/plain; charset=utf-8`, `attachment; filename="sismocheck_rapport_2026-12-09_1430.tex"` | 409 `aucun_diagnostic` |
| GET | `/api/diagnostic.json` | `application/json`, `attachment; filename="sismocheck_diagnostic_2026-12-09_1430.json"` | 409 `aucun_diagnostic` |

- Le PDF et le `.tex` sont générés **à la demande** par `generer_rapport()`
  avec le modèle complété en session et `date_rapport` = date du jour au
  format ISO (`YYYY-MM-DD`). Ils ne sont **pas** stockés : chaque appel
  régénère (coût négligeable, pas de fichiers orphelins).
- Les fichiers temporaires de génération vivent dans un
  `tempfile.TemporaryDirectory` par requête et sont supprimés après envoi
  (`send_file` + `after_this_request` ou lecture en mémoire puis envoi —
  les PDF font quelques dizaines de Ko, la lecture en mémoire est autorisée).
- Le nom de fichier utilise la date et l'heure locales (`YYYY-MM-DD_HHMM`).
- `diagnostic.json` : même contenu que l'export Tkinter
  (`{"modele", "resume", "score", "niveau", "criteres", "cout",
  "recommandations"}`) — compatibilité v0.2 conservée.
- Si `generer_rapport()` lève `ValueError` (placeholder restant) → 500
  `rapport_incomplet` (« Le modèle de rapport contient un champ non rempli.
  Signalez-le — c'est un bug, pas une erreur de saisie. »). Ce cas ne doit
  jamais arriver (test `test_rapport.py` existant).

### 2.8 Format d'erreur unique (toutes les routes API)

```json
{"ok": false, "erreur": {"code": "robot_deja_ouvert", "message": "Robot est déjà ouvert. Fermez-le puis réessayez.", "details": "Code retour extracteur : 3"}}
```
- `code` : identifiant stable, en `snake_case`, documenté dans le catalogue
  (§2.9). Le frontend ne teste **jamais** le texte du message, seulement
  `code`.
- `message` : français, compréhensible par un étudiant GC3, avec une action
  (« Fermez-le puis réessayez », « Utilisez un modèle .json »).
- `details` : technique, optionnel, affiché dans une zone « Détails »
  repliable (jamais dans le toast principal).
- `ok: false` est toujours présent ; le code HTTP est celui du catalogue.

### 2.9 Catalogue d'erreurs

| HTTP | `code` | Message (français) | Déclencheur |
|---|---|---|---|
| 400 | `fichier_manquant` | « Aucun fichier reçu. Choisissez un fichier .rtd ou .json. » | `POST /api/import` sans fichier |
| 400 | `extension_refusee` | « Seuls les fichiers .rtd (Robot) et .json (modèle) sont acceptés. » | Autre extension |
| 400 | `json_illisible` | « Le fichier .json est illisible (JSON invalide). Vérifiez le fichier. » | JSON invalide / racine non-objet / signature OLE dans un `.json` |
| 400 | `modele_invalide` | « Le modèle contient des champs invalides : <liste>. Corrigez-les et réessayez. » | Type/domaine invalide (§6.2) |
| 400 | `parametre_invalide` | « Paramètre invalide : <champ> = <valeur> (<attendu>). » | `POST /api/parametres` invalide |
| 400 | `fichier_corrompu` | « Ce fichier n'est pas un fichier Robot .rtd valide (en-tête incorrect). » | `.rtd` sans signature OLE |
| 404 | `exemple_inconnu` | « Exemple inconnu. Choisissez : conforme, irrégulier, etude. » | `POST /api/exemples/<autre>` |
| 404 | `job_inconnu` | « Suivi d'extraction inconnu (job expiré ou inexistant). Relancez l'import. » | `GET /api/jobs/<id inconnu>` |
| 409 | `aucun_modele` | « Chargez d'abord un modèle .json (un .rtd doit être extrait avant). » | Diagnostic/paramètres sans modèle (même texte que Tkinter) |
| 409 | `aucun_diagnostic` | « Lancez d'abord le diagnostic. » | Export sans diagnostic (même texte que Tkinter) |
| 409 | `extraction_en_cours` | « Une extraction est déjà en cours. Attendez sa fin avant d'en lancer une autre. » | Second import `.rtd` pendant un job actif |
| 409 | `original_modifie` | « ERREUR DE SÉCURITÉ : le fichier d'origine a changé pendant l'extraction. Le résultat n'a pas été utilisé. » | Code retour extracteur 2 |
| 413 | `fichier_trop_gros` | « Fichier trop volumineux (limite 100 Mo). » | Upload > 100 Mo |
| 500 | `extraction_echouee` | « L'extraction a échoué : <détail technique tronqué à 800 caractères>. » | Code retour extracteur 1 |
| 500 | `extraction_timeout` | « Robot n'a pas répondu en 120 s. Nos processus Robot ont été terminés. Réessayez avec un modèle plus petit ou vérifiez Robot. » | Timeout extracteur |
| 500 | `rapport_incomplet` | « Le modèle de rapport contient un champ non rempli. » | `ValueError` de `remplir_tex` |
| 501 | `extraction_non_disponible` | « Extraction Robot : Windows uniquement. Sur ce poste, utilisez un modèle .json ou un exemple. » | Import `.rtd` hors Windows |
| 502 | `robot_indisponible` | « Robot Structural Analysis est introuvable ou sans licence. Vérifiez l'installation Autodesk et la licence, puis réessayez. » | `Interop.RobotOM.dll` introuvable / `RobotApplication()` lève une erreur de licence ou COM |
| 500 | `erreur_interne` | « Erreur interne. Réessayez ; si le problème persiste, relancez l'application. » | Toute exception non classée (journalisée côté serveur, jamais exposée brute) |

**Règle :** aucun message d'erreur n'expose de traceback, de chemin absolu
serveur ou de détail COM brut au-delà de 800 caractères tronqués.

---

## 3. UX — machine à états

### 3.1 États et transitions

```
                    POST /api/import (.json) ──────────────┐
                    POST /api/exemples/<nom>               │
  ┌──────────────┐                                           ▼
  │ aucun_modele │ ── POST /api/import (.rtd) ──▶ import_en_cours ── job terminé ──▶
  │              │                                  │  (202, polling)      │
  │  (démarrage, │                                  │  job échec ──────────┘ (reste aucun_modele
  │   ou reset)  │                                  │                      ou modèle précédent)
  └──────┬───────┘                                  ▼
         │                                   ┌──────────────┐
         └──────────────────────────────────▶│ modele_charge│
                                               │ (modèle en  │
                                               │  session,   │
                                               │  paramètres │
                                               │  manquants?)│
                                               └──────┬───────┘
                                                      │ POST /api/parametres (optionnel)
                                                      │ POST /api/diagnostiquer
                                                      ▼
                                               ┌──────────────┐
                                               │diagnostic_pret│ ── GET /api/rapport/* ──▶ rapport_pret
                                               │ (score, R1–R11│        (état informatif : le rapport
                                               │  coût, recos) │         est généré à la demande)
                                               └──────────────┘
  POST /api/nouveau (reset) : depuis n'importe quel état ──▶ aucun_modele
  (efface modèle, diagnostic, coût, job ; supprime les fichiers temporaires
   du job précédent — voir §4.6)
```

Notes :

- Il n'y a **pas** d'état « paramètres incomplets » séparé : c'est
  `modele_charge` + `parametres_manquants` non vide (fourni par
  `/api/etat`). Le diagnostic **peut** être lancé avec des paramètres
  manquants : le moteur marquera R1–R3 « non vérifiable » au lieu de bloquer.
  C'est un choix délibéré (identique à Tkinter, qui ne bloque pas non plus) :
  l'UI **avertit** (« 3 paramètres manquants — le diagnostic sera
  incomplet ») mais ne bloque pas. Seul le cas « aucun modèle » bloque.
- `rapport_pret` est informatif : il signifie « au moins un export a été
  généré depuis ce diagnostic ». Il ne change rien aux transitions.
- Un nouvel import (`.json`, exemple ou `.rtd` réussi) **remplace** le modèle
  et **efface** le diagnostic et le coût précédents (ils ne correspondent
  plus au modèle). L'UI confirme si un diagnostic existe déjà
  (« Importer un nouveau modèle effacera le diagnostic actuel. Continuer ? »).
- Un job `.rtd` en échec **ne touche pas** au modèle/diagnostic en cours.

### 3.2 Ce que chaque écran montre dans chaque état

| Écran | `aucun_modele` | `import_en_cours` | `modele_charge` | `diagnostic_pret` / `rapport_pret` |
|---|---|---|---|---|
| **Accueil** | Hero + 3 cartes étapes + 3 boutons exemples. Stepper : étape 1 active. | Idem + bannière « Extraction en cours… » (lien vers `/import`). | Cartes « Modèle chargé : <fichier> » + bouton « Voir le diagnostic » si diagnostic, sinon « Compléter les paramètres ». | Idem + carte résultat (score + niveau) + bouton « Télécharger le rapport ». |
| **Import** | Dropzone active, liste des exemples, rappel sécurité (« copie uniquement, original jamais modifié »). | Dropzone **désactivée**, barre de progression + étape courante + bouton « Annuler » (voir §4.5 — annuler = abandon du polling côté client ; le job serveur continue jusqu'à son timeout, il n'est pas tué à distance, voir §9). | Résumé du modèle (tableau §2.2) + avertissements d'extraction + bouton « Compléter les paramètres ». | Idem + bandeau « Diagnostic déjà calculé pour ce modèle » + lien résultats. |
| **Paramètres** | Champs **désactivés**, bannière d'avertissement + bouton « Importer un modèle ». | Champs désactivés, bannière « Extraction en cours ». | Champs actifs. Les champs déjà renseignés par le modèle sont **pré-remplis et désactivés** (valeur Robot/modèle, non modifiable). Les champs manquants sont vides, marqués « à saisir ». Bouton « Lancer le diagnostic » actif. Aide contextuelle par champ (source RPS). | Champs affichés en lecture seule (valeurs utilisées) + bouton « Nouveau diagnostic » (reset) + lien résultats. |
| **Résultats** | Redirection `/parametres` + flash. | Redirection `/parametres` + flash. | Redirection `/parametres` + flash (« Lancez d'abord le diagnostic »). | Anneau score, cartes D / V_RPS / V_Robot / ratio, tableau R1–R11 (filtres par statut), barre de coût, recommandations triées (non-conformités puis compléments). Bouton « Voir le rapport ». |
| **Rapport** | Redirection `/parametres` + flash. | Redirection `/parametres` + flash. | Redirection `/parametres` + flash. | Aperçu (score, niveau, fourchette de coût, nombre de critères par statut) + 3 boutons : PDF, `.tex`, diagnostic JSON. Note « PDF généré à l'instant, noir et blanc, académique ». |

**Stepper (toutes les pages) :** 1 Import → 2 Paramètres → 3 Diagnostic →
4 Rapport. Étape courante = surlignée ; étapes futures = grisées et
non cliquables tant que l'état ne les permet pas ; étapes passées =
cliquables (retour en arrière autorisé).

**Toasts :** succès (vert, 4 s), avertissement (ambre, 6 s), erreur (rouge,
persistant jusqu'à fermeture). Un seul toast à la fois ; le suivant remplace
le précédent.

---

## 4. Le problème `.rtd`, résolu précisément

### 4.1 Le problème

Un navigateur ne donne **jamais** le chemin disque d'un fichier choisi par
l'utilisateur : `input type="file"` / drag & drop ne fournit que le contenu
(octets) et le nom. L'extracteur actuel attend un chemin (`Path(args.rtd)`)
et promet « l'original n'est jamais modifié ». Dans le web, **il n'y a pas
d'original accessible** : le fichier reçu est déjà une copie. La sécurité
doit donc être redéfinie sans perdre ses garanties.

### 4.2 Principe retenu (décision)

> **La copie uploadée devient « l'original » pour l'extracteur.**
> Le fichier sur le disque de l'utilisateur n'est jamais ouvert, jamais lu,
> jamais touché par le serveur : seul son contenu, envoyé par le navigateur,
> est traité. L'extracteur applique ensuite ses propres règles (copie +
> empreinte + vérification) **à cette copie uploadée**, exactement comme il
> le ferait avec un chemin local.

Conséquence honnête à afficher dans l'UI : « Votre fichier est envoyé
(localhost uniquement) vers l'application sur ce PC. L'application travaille
sur une copie ; votre fichier d'origine n'est pas modifié. » Aucune donnée
ne quitte la machine (bind 127.0.0.1, §6.1).

### 4.3 Où atterrit la copie uploadée

```
tempfile.gettempdir() / sismocheck_web_<job_id> /
    ├── upload.rtd            # copie uploadée, nom d'origine conservé en session
    │                         # (fichier_source), jamais le nom brut sur disque
    └── modele.json           # sortie de l'extracteur (écrit par le sous-processus)
```

- Un dossier par job, nommé par `job_id` (UUID v4), jamais par le nom du
  fichier utilisateur.
- Le nom de fichier sur disque est **fixe** : `upload.rtd`
  (ou `upload.json`). Le nom d'origine est conservé **en session uniquement**
  (`fichier_source`) et sert pour l'affichage et le rapport. Aucun
  `secure_filename()` n'est nécessaire pour le chemin, mais le nom d'origine
  est quand même nettoyé à l'affichage (pas de chemin, pas de `../`).
- Le dossier est créé avec `tempfile.mkdtemp(prefix="sismocheck_web_")`.
- L'écriture de l'upload se fait **en streaming** (lecture par blocs de
  1 Mo depuis `request.files`, écriture immédiate) : pas de chargement
  complet en mémoire.

### 4.4 Invocation de l'extracteur : sous-processus, pas en processus

**Décision : sous-processus (comme `app_tk.py` le fait déjà), jamais
d'appel COM en processus dans Flask.**

Justifications :

1. **COM + threads Flask = danger.** `pythonnet` / COM exige un appartement
   STA par thread ; le serveur Flask (threaded) et le reloader créeraient
   des COM dans des threads imprévisibles. Le sous-processus isole COM dans
   un processus Python neuf, à usage unique.
2. **Réutilisation sans modification.** L'extracteur CLI existe, ses codes
   retour sont définis, ses tests existent. Le web ne fait que l'appeler.
3. **Kill propre.** En cas de timeout, on peut tuer le sous-processus et ses
   processus Robot (c'est déjà le rôle de `terminer_nos_processus()` dans
   l'extracteur) sans tuer le serveur Flask.
4. **Parité Tkinter.** `app_tk.py` (version corrigée) appelle déjà
   `[sys.executable, "-m", "sismocheck.extracteur_robot", p, "-o", sortie,
   "--timeout", "120"]` avec `subprocess.run(..., timeout=180)`. Le web
   reprend **exactement** cette commande, avec les mêmes valeurs.

**Commande exacte (job worker) :**
```
[sys.executable, "-m", "sismocheck.extracteur_robot",
 <chemin_upload_rtd>, "-o", <chemin_modele_json>, "--timeout", "120"]
cwd = racine du projet (dossier contenant sismocheck/)
timeout subprocess.run = 180 s
capture_output = True, text = True
```
- Pas de `--calcul` en v0.3 (voir §10, question 3).
- Pas de `--dll` sauf si `Interop.RobotOM.dll` n'est pas trouvé : dans ce
  cas l'erreur remonte telle quelle (502 `robot_indisponible`).

**Thread + job :** un `threading.Thread` (daemon) par job exécute le
`subprocess.run`. Le job est un dict en mémoire (§5) mis à jour par le
worker. Un seul job actif à la fois : un `threading.Lock` global
(`EXTRACTION_LOCK`) ; un second import `.rtd` pendant un job actif → 409
`extraction_en_cours` (sans créer de job).

**Étapes et progression affichée** (valeurs fixes — la progression réelle
de Robot n'est pas observable, voir §11.1) :

| Étape (`etape`) | `progression` | Message affiché |
|---|---|---|
| `upload` | 5 | « Envoi du fichier… » |
| `copie_verifiee` | 15 | « Copie vérifiée (SHA-256)… » |
| `robot_ouvert` | 30 | « Ouverture de Robot (copie, invisible)… » |
| `robot_lecture` | 60 | « Lecture du modèle dans Robot… » |
| `robot_ferme` | 85 | « Fermeture de Robot (sans sauvegarde)… » |
| `verification_original` | 95 | « Vérification de la copie (hash, taille, date)… » |
| `termine` | 100 | « Extraction réussie : X nœuds, Y barres. » |
| `echec` | — (dernière valeur) | Message d'erreur (§2.9) |

Le worker ne peut pas connaître les étapes intermédiaires (le sous-processus
ne les émet pas) : il met à jour `etape`/`progression` sur une **horloge**
— `robot_ouvert` dès le lancement du sous-processus, `robot_lecture` après
10 s, `robot_ferme` quand le sous-processus se termine, puis
`verification_original` pendant la relecture du JSON. C'est une progression
**indicative**, libellée comme telle dans l'UI (« Progression indicative —
Robot ne renvoie pas d'avancement »). Ne jamais afficher un pourcentage
comme une mesure.

### 4.5 Déroulement complet du job (algorithme)

```
1. POST /api/import (.rtd)
   - validations §2.3 (extension, taille, plateforme, lock)
   - job_id = uuid4 ; créer dossier temp ; écrire upload.rtd en streaming
   - sha256_upload = sha256(upload.rtd)  [fonction extracteur_robot.sha256]
   - job = {statut: en_cours, etape: upload, progression: 5, erreur: None}
   - démarrer thread worker ; répondre 202 {job_id}
2. Worker (thread)
   - job.etape = copie_verifiee (15)
   - job.etape = robot_ouvert (30) ; lancer subprocess.run(cmd, timeout=180)
   - après 10 s (si toujours en cours) : job.etape = robot_lecture (60)
   - attendre la fin du sous-processus :
     * TimeoutExpired (180 s) → tuer le sous-processus (process.kill) ;
       job.echec(extraction_timeout)
     * returncode 3 → job.echec(robot_deja_ouvert)
     * returncode 2 → job.echec(original_modifie)
     * returncode 1 → job.echec(extraction_echouee, details = stdout+stderr tronqués à 800 car.)
     * returncode 0 → lire modele.json :
       - JSON illisible → job.echec(extraction_echouee, "Modèle JSON illisible")
       - OK → job.etape = robot_ferme (85), puis verification_original (95)
       - normaliser le modèle (voir §4.7) ; stocker en session ;
         job.termine(modele_resume, parametres_manquants) ; étape session = modele_charge
     * FileNotFoundError / OSError au lancement (pythonnet absent, dll absente)
       → job.echec(robot_indisponible)
   - dans tous les cas : job.heure_fin = maintenant
3. Client : polling GET /api/jobs/<job_id> toutes les 2 s jusqu'à termine/echec
   (abandon client à 200 s ; le serveur, lui, a déjà tué le job à 180 s).
```

**Valeurs de timeout (à ne pas confondre) :**

| Timeout | Valeur | Où | Pourquoi |
|---|---|---|---|
| `--timeout` extracteur | 120 s | Argument CLI | Temps max laissé à Robot pour répondre (règle existante, `_executer_avec_timeout`) |
| `subprocess.run(timeout=…)` | 180 s | Worker web | Marge de 60 s au-dessus des 120 s (démarrage Python + fermeture COM + écriture JSON) |
| Polling client | abandon à 200 s | `app.js` | Marge au-dessus des 180 s serveur |
| `tasklist` (dans `pids_robot()`) | 15 s | Extracteur (existant) | Inchangé |

**Bouton « Annuler » (écran import) :** il **arrête le polling** et ramène
l'utilisateur à l'écran d'import ; il **ne tue pas** le job serveur
(tuer un Robot en cours d'écriture risquerait de corrompre la copie et de
laisser un processus orphelin). Le job continue en arrière-plan jusqu'à
sa fin ou son timeout, puis son dossier temporaire est nettoyé (§4.6).
L'UI l'explique : « L'extraction continue en arrière-plan et sera
abandonnée automatiquement. » Si l'utilisateur relance un import pendant
ce temps : 409 `extraction_en_cours` (le lock est toujours pris).

### 4.6 Nettoyage des fichiers temporaires

| Déclencheur | Action |
|---|---|
| Job terminé ou en échec + consultation du résultat | Le dossier du job est **conservé** tant que le modèle est en session (le `modele.json` peut être relu). |
| Nouvel import (n'importe quel type) ou `POST /api/nouveau` | Supprimer le dossier temp du job précédent (`shutil.rmtree(ignore_errors=True)`). |
| Job en échec | Supprimer immédiatement `upload.rtd` et `modele.json` (s'il existe, partiel) ; garder le dossier vide jusqu'au prochain import (ou le supprimer aussi — au choix de l'implémenteur, mais **documenter** le choix). |
| Arrêt du serveur (Ctrl+C / fermeture) | Les dossiers `sismocheck_web_*` restants dans le temp sont orphelins : `lancer.bat`/`lancer.sh` les suppriment au **démarrage suivant** (nettoyage des préfixes `sismocheck_web_*` vieux de plus de 24 h). Ne jamais supprimer au démarrage un dossier de moins de 24 h (un autre processus pourrait tourner). |
| Export PDF/TeX | Fichiers générés dans un `TemporaryDirectory` par requête, supprimés après envoi (§2.7). |

**Jamais** de suppression du fichier d'origine de l'utilisateur : le serveur
n'en connaît pas le chemin et ne doit jamais le deviner (pas de
reconstruction de chemin depuis `fichier_source`).

### 4.7 Normalisation du modèle extrait (couche web uniquement)

Après lecture du `modele.json` produit par l'extracteur, avant stockage en
session, appliquer ces normalisations **sans modifier l'extracteur** :

1. `modele["sha256"] = modele.pop("sha256_original", None)` — voir §11.4
   (le rapport lit `sha256`, l'extracteur écrit `sha256_original`).
2. `modele["fichier_source"]` = nom d'origine uploadé (déjà écrit par
   l'extracteur depuis le nom de la copie — vérifier qu'il vaut bien le nom
   d'origine, sinon le remplacer par le nom d'origine conservé en session).
3. Ne **pas** remplir `zone_acceleration` / `zone_vitesse` / `classe_batiment`
   / `site` : ils restent à `null` (l'extracteur les met à `null`, l'UI les
   fera saisir).
4. Ne **pas** convertir les `null` en 0 (règle moteur : un échec de lecture
   vaut `None` + avertissement, jamais 0).
5. Conserver `extraction_avertissements` tel quel (affiché dans l'écran
   import et dans les résultats).

---

## 5. Session / état en mémoire

### 5.1 Choix : pas de base de données, pas de session Flask côté client

- **Un seul diagnostic à la fois** (décision produit : l'outil sert à
  diagnostiquer un bâtiment, pas à gérer un portefeuille).
- La session Flask (cookie signé côté client) est **inadaptée** : un modèle
  JSON + un diagnostic sérialisé dépassent la taille raisonnable d'un cookie
  (4 Ko) et exposeraient les données au navigateur.
- **État serveur en mémoire** : un dict global `ETAT` (module
  `sismocheck/web/session.py`), protégé par un `threading.Lock`, avec :
  ```python
  ETAT = {
      "session_id": str,          # UUID v4, créé au démarrage, stocké dans
                                  # un cookie HttpOnly SameSite=Lax (voir §6.1)
      "modele": dict | None,      # modèle brut importé (JSON ou extrait)
      "modele_complet": dict | None,  # modèle + paramètres saisis (copie)
      "diagnostic": dict | None,  # diagnostic sérialisé (§2.5)
      "cout": dict | None,        # coût sérialisé (§2.5)
      "etape": str,               # machine à états (§3.1)
      "job": dict | None,         # dernier job d'extraction (§4.4)
      "fichier_source": str | None,
      "date_import": str | None,  # ISO
  }
  ```
- **Un seul utilisateur** : l'application est locale, mono-poste,
  mono-navigateur. Si deux onglets sont ouverts, ils partagent le même état
  (même cookie) — c'est accepté et documenté ; il n'y a pas de gestion
  multi-session en v0.3.
- **Redémarrage serveur = état perdu** : l'utilisateur doit réimporter.
  C'est acceptable (import = 10 secondes pour un `.json`) et c'est le prix
  de l'absence de base de données. L'UI le signale si `/api/etat` répond
  `aucun_modele` après un redémarrage.

### 5.2 Ce qui est conservé, ce qui ne l'est pas

| Conservé en session | Non conservé (jeté) |
|---|---|
| Modèle brut + modèle complété | Le contenu binaire du `.rtd` après extraction (dossier temp nettoyé, §4.6) |
| Diagnostic + coût sérialisés | Les PDF/TeX générés (régénérés à la demande) |
| Dernier job (statut, erreur, résumé) | Les jobs terminés plus anciens (écrasés par le suivant) |
| `fichier_source`, date d'import | Aucun historique, aucun log de diagnostics passés |

### 5.3 Limites

- **Upload :** 100 Mo max (`MAX_CONTENT_LENGTH = 100 * 1024 * 1024`).
  Au-delà : Flask renvoie 413 avant même d'atteindre la route — le handler
  d'erreur Flask (`errorhandler(413)`) doit convertir cette réponse en
  format d'erreur unique (§2.8) avec le code `fichier_trop_gros`.
- **Modèle JSON :** pas de limite de taille propre (un modèle fait
  quelques Ko) ; la limite upload s'applique.
- **Jobs :** un seul job conservé (le dernier). Les anciens `job_id` répondent
  404 `job_inconnu` après remplacement.
- **Mémoire :** un modèle + un diagnostic = < 100 Ko. Aucun risque mémoire
  en usage normal.

---

## 6. Sécurité / règles localhost

### 6.1 Réseau

- **Bind :** `app.run(host="127.0.0.1", port=5000)` — **jamais**
  `0.0.0.0`. L'application n'est joignable que depuis le PC lui-même.
- **Reloader :** `use_reloader=False` (obligatoire : le reloader lance deux
  processus, ce qui casserait l'état en mémoire, le lock d'extraction et
  doublerait les jobs).
- **Threaded :** `threaded=True` (obligatoire : le polling
  `GET /api/jobs/<id>` doit répondre pendant que le worker d'extraction
  tourne).
- **Debug :** `debug=False` en usage normal. Le mode debug n'est autorisé
  qu'en développement, jamais pour la démo (il expose le debugger Werkzeug).
- **Ouverture navigateur :** `lancer.bat` / `lancer.sh` attendent que le
  port 5000 réponde (boucle `curl` / PowerShell `Test-NetConnection`,
  max 15 s) puis ouvrent `http://127.0.0.1:5000` dans le navigateur par
  défaut. Si le port est occupé (une autre instance tourne) : message
  « SismoCheck est déjà en cours (http://127.0.0.1:5000). Fermez l'autre
  fenêtre avant de relancer. » et arrêt (ne pas tuer l'autre instance).
- **Cookies :** `SESSION_COOKIE_HTTPONLY=True`,
  `SESSION_COOKIE_SAMESITE="Lax"`, `SESSION_COOKIE_SECURE=False`
  (http local, pas de HTTPS en localhost). Le cookie ne contient que
  `session_id` (UUID), aucune donnée métier.

### 6.2 Validation des entrées (tableau)

| Champ | Type accepté | Domaine | Rejet sinon |
|---|---|---|---|
| `zone_acceleration`, `zone_vitesse` | `int` (pas `bool`, pas `str`) | 0–4 | 400 `parametre_invalide` / `modele_invalide` |
| `classe_batiment` | `str` | `I`, `II`, `III` | idem |
| `site` | `str` | `S1`–`S5` | idem |
| `periode_fondamentale_s` | `int`/`float` | > 0 et ≤ 10 | idem |
| `systeme_contreventement` | `str` | `portiques`, `portiques_voiles`, `voiles`, `voiles_couples` | idem |
| `ductilite` | `str` | `ND1`, `ND2`, `ND3` | idem |
| `saillie_x_m`, `saillie_y_m` | `int`/`float` | ≥ 0 | idem |
| `hauteur_totale_m`, `longueur_m`, `largeur_m`, `poids_total_kN`, `surface_totale_m2` | `int`/`float` | > 0 | idem (modèle JSON) |
| `nb_poteaux_a_chemiser` | `int` | ≥ 0 | idem |
| `surface_voiles_a_ajouter_m2` | `int`/`float` | ≥ 0 | idem |
| `niveaux` | `list` d'objets `{nom, z_m, hauteur_m, nb_noeuds, rigidite?, masse?}` | — | Structure invalide → 400 (vérifier que c'est une liste ; les champs internes ne sont pas re-validés un par un, le moteur les ignore s'ils sont absents) |

**Règles générales :**
- `null` est toujours accepté (c'est « non renseigné »).
- Les chaînes numériques (`"2"`) sont **rejetées** (pas de conversion
  silencieuse) : le frontend envoie des nombres JSON.
- Les `bool` Python (`True`/`False`) sont rejetés là où un `int` est attendu
  (`isinstance(True, int)` est vrai en Python — le validateur doit tester
  `type(x) is int`).
- Les champs inconnus dans le modèle JSON sont tolérés ; les champs inconnus
  dans `POST /api/parametres` sont **ignorés silencieusement** (pas d'erreur,
  pas d'application).

### 6.3 Aucun appel Internet, aucun CDN

- Aucune police externe, aucune librairie JS externe, aucune image externe.
  Le logo est local : `sismocheck/web/static/img/logo.png`, référencé par
  `url_for('static', filename='img/logo.png')`.
- Aucun appel réseau sortant (pas de télémétrie, pas de vérification de mise
  à jour). Vérification : lancer l'app avec le Wi-Fi coupé — tout doit
  fonctionner.
- En-têtes de sécurité (à poser dans `app.py`, `after_request`) :
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`
  (l'app ne doit pas être intégrée dans une iframe).

### 6.4 Fichiers

- Extensions acceptées : `.rtd`, `.json` uniquement (vérifiées sur le nom
  **et** sur le contenu : signature OLE pour `.rtd`, JSON parse pour
  `.json` — voir §2.3).
- Aucun chemin fourni par l'utilisateur n'est jamais utilisé tel quel comme
  chemin disque (noms fixes `upload.rtd` / `modele.json` dans un dossier
  UUID, §4.3).
- Le `.tex` et le PDF sont générés depuis des chemins temporaires internes,
  jamais depuis un chemin utilisateur.

---

## 7. Lancement

### 7.1 Commandes

```bash
# Développement / Linux / Mac (sans Robot)
python -m sismocheck.web.app

# Windows (avec Robot)
python -m sismocheck.web.app
# ou double-clic : lancer.bat
```

`python -m sismocheck.web.app` exige un bloc `if __name__ == "__main__":`
dans `sismocheck/web/app.py` qui appelle `create_app().run(host="127.0.0.1",
port=5000, threaded=True, use_reloader=False, debug=False)`.

### 7.2 `lancer.bat` (Windows) — comportement exact

1. Se placer dans le dossier du script (`cd /d %~dp0`).
2. Nettoyer les dossiers temporaires `sismocheck_web_*` de plus de 24 h
   (voir §4.6).
3. Si `.venv\Scripts\python.exe` existe, l'utiliser ; sinon `python`.
4. Vérifier que Flask est installé (`python -c "import flask"`) ; sinon
   afficher « Installez d'abord les dépendances : pip install -r
   requirements.txt » et pause.
5. Démarrer le serveur en arrière-plan, attendre le port 5000 (max 15 s).
6. Ouvrir `http://127.0.0.1:5000` (`start http://127.0.0.1:5000`).
7. Afficher « SismoCheck tourne sur http://127.0.0.1:5000 — fermez cette
   fenêtre pour arrêter. » et attendre (le serveur tourne au premier plan
   ou la fenêtre reste ouverte tant que le serveur vit — au choix de
   l'implémenteur, mais la fermeture de la fenêtre doit arrêter le serveur).

`lancer.sh` : même comportement en shell POSIX (sans étape Robot ;
l'extraction `.rtd` répondra 501 sur ce poste, ce qui est le comportement
attendu).

### 7.3 Factory `create_app()` — pourquoi

`app.py` expose `create_app(config=None)` qui construit et retourne
l'application Flask. Les tests utilisent `create_app({"TESTING": True})`
avec le client de test Flask — sans jamais démarrer de serveur ni ouvrir de
port. Le point d'entrée `__main__` n'est que 3 lignes.

---

## 8. Ordre de construction (phases A–E du plan général)

**Règle de séquencement :** on ne passe à la phase suivante que quand le
contrôle de la phase en cours est vert. On ne polit pas le design avant que
les chiffres soient justes.

### Phase A — Squelette + design (backend : routes pages + `/api/etat`)

1. Ajouter `Flask>=3.0` à `requirements.txt` ; installer dans le venv.
2. Créer `sismocheck/web/__init__.py`, `app.py` (factory + `__main__`),
   `session.py` (état vide, `etape = aucun_modele`).
3. Créer `templates/base.html` + `templates/accueil.html` (le designer UI
   fournit le CSS ; le backend fournit la structure Jinja et le stepper).
4. Créer `lancer.bat` / `lancer.sh` (version minimale : étapes 1, 3, 5, 6, 7
   de §7.2 ; le nettoyage temp arrive en phase D).
5. Route `GET /` + `GET /api/etat` (réponse minimale : étape + `null` partout).
   **Contrôle :** `python -m sismocheck.web.app` → `http://127.0.0.1:5000`
   affiche l'accueil ; `curl http://127.0.0.1:5000/api/etat` retourne
   `{"etape": "aucun_modele", ...}` ; `pytest` 21/21 toujours vert.

### Phase B — Import + paramètres + diagnostic (le cœur)

1. `validation.py` (tableau §6.2) + `serialisation.py`
   (`critere -> dict`, `diagnostic -> dict`, `cout -> dict`).
2. `POST /api/import` pour `.json` uniquement (synchrone) +
   `POST /api/exemples/<nom>` + `GET /api/etat` complet.
3. `POST /api/parametres` (règles de fusion §2.5) +
   `POST /api/diagnostiquer` (appel `diagnostiquer()` + `estimer()`).
4. Pages `/import`, `/parametres` (formulaires + aide contextuelle),
   `/resultats` (rendu serveur minimal : score, tableau critères, coût —
   le design final arrive en phase C).
5. `POST /api/nouveau` (reset, §3.1).
   **Contrôle :** avec l'exemple conforme : score **4/100** ; irrégulier :
   **54/100** ; `etude` : score 34/100, coût « non évaluable ».
   `pytest` 21/21 + nouveaux tests web de la phase B verts (voir §9).

### Phase C — Résultats + coût (l'écran « wow »)

1. Page `/resultats` finale : anneau de score (SVG, valeur depuis
   `/api/etat` ou contexte Jinja), 4 cartes (D, V_RPS, V_Robot, ratio —
   le ratio est calculé côté **template/JS** depuis `effort_tranchant_base_robot_kN`
   et `effort_tranchant_rps_kN`, jamais côté moteur), tableau R1–R11 avec
   filtres par statut (JS, filtrage côté client sur les données déjà
   présentes), barre de coût (fourchette basse–haute), recommandations triées
   (l'ordre vient du moteur, ne pas re-trier).
2. `app.js` : filtres, toasts, mise à jour du stepper.
   **Contrôle :** comparaison chiffrée avec Tkinter : mêmes scores, mêmes
   D (conforme 2.02, irrégulier 1.29), mêmes V_RPS (conforme ≈ 409 kN,
   irrégulier ≈ 597 kN), mêmes fourchettes de coût. Capture d'écran des
   5 écrans pour le dossier.

### Phase D — Extraction `.rtd` + rapport + finitions

1. `extraction.py` (job, thread, lock, sous-processus §4.4–4.5) +
   `POST /api/import` pour `.rtd` (202 + polling) + `GET /api/jobs/<id>`.
2. Exports : `GET /api/rapport/pdf`, `/api/rapport/tex`,
   `/api/diagnostic.json` + page `/rapport`.
3. Nettoyage temp (§4.6) + nettoyage au démarrage dans `lancer.bat`/`lancer.sh`.
4. Messages d'erreur complets (§2.9) + en-têtes de sécurité (§6.3).
   **Contrôle (Windows, Robot installé) :** import `etude.rtd` → job
   terminé, 54 nœuds / 12 barres (ou les valeurs lues), avertissement
   « période modale : non lue automatiquement » présent, diagnostic
   lançable, PDF téléchargé et lisible. Test du cas « Robot déjà ouvert »
   → erreur `robot_deja_ouvert` en moins de 10 s (pas de blocage).
   Sur Linux : import `.rtd` → 501 `extraction_non_disponible`.

### Phase E — Validation + documentation

1. Compléter `tests/test_web.py` (liste §9).
2. Mettre à jour `README.md` (nouvelle arborescence, lancement web,
   Tkinter marqué « déprécié — secours v0.3 »), `DOSSIER_PHASES.md`
   (nouvelle phase 10 : migration web, avec les décisions de ce document),
   `PLAN_WEB_v0.3.md` (§8 : cocher les critères).
3. Script de démo (§10) répété 2 fois de suite sans erreur.
4. Commit + push GitHub v0.3 (vérifier le head distant avant, comme en v0.2).
   **Contrôle final :** `pytest` : 21 tests existants + tests web, tous verts ;
   checklist d'acceptation §8 de `PLAN_WEB_v0.3.md` (6 points) validée un
   par un ; captures des 5 écrans annexées au dossier.

---

## 9. Tests à écrire — `tests/test_web.py`

Style existant à suivre : pytest, fixtures `tmp_path`, imports avec
`sys.path.insert(0, ...)` comme dans `test_rapport.py`, client Flask via
`create_app({"TESTING": True}).test_client()`. **Aucun test ne doit exiger
Robot, Windows ou un port réseau.** Les tests d'extraction mockent le
sous-processus (`unittest.mock.patch` sur `subprocess.run` ou sur la
fonction qui le lance dans `extraction.py`).

### 9.1 Pages et état

| # | Nom du test | Ce qu'il vérifie |
|---|---|---|
| 1 | `test_accueil_200` | `GET /` → 200, contient « SismoCheck ». |
| 2 | `test_etat_initial` | `GET /api/etat` → `etape == "aucun_modele"`, `modele is None`, `parametres_manquants` contient les 4 clés. |
| 3 | `test_resultats_sans_diagnostic_redirige` | `GET /resultats` sans diagnostic → redirection (302) vers `/parametres`. |
| 4 | `test_rapport_sans_diagnostic_redirige` | `GET /rapport` sans diagnostic → redirection (302) vers `/parametres`. |

### 9.2 Import `.json` et exemples

| # | Nom du test | Ce qu'il vérifie |
|---|---|---|
| 5 | `test_import_json_conforme` | Upload `modele_conforme.json` → 200, `type == "json"`, `modele_resume["fichier_source"]` correct, étape `modele_charge`. |
| 6 | `test_import_json_illisible` | Upload d'un contenu non-JSON → 400 `json_illisible`. |
| 7 | `test_import_extension_refusee` | Upload `notes.txt` → 400 `extension_refusee`. |
| 8 | `test_import_sans_fichier` | POST sans champ `fichier` → 400 `fichier_manquant`. |
| 9 | `test_import_json_champ_invalide` | JSON avec `zone_acceleration: 9` → 400 `modele_invalide` (liste des champs). |
| 10 | `test_import_json_faux_rtd` | Fichier `.json` commençant par la signature OLE → 400 `json_illisible`. |
| 11 | `test_exemple_conforme` | `POST /api/exemples/conforme` → 200, étape `modele_charge`. |
| 12 | `test_exemple_inconnu` | `POST /api/exemples/xyz` → 404 `exemple_inconnu`. |
| 13 | `test_exemple_traversal` | `POST /api/exemples/..%2F..%2Fsecret` → 404 (jamais de lecture hors `exemples/`). |

### 9.3 Paramètres et diagnostic (les chiffres ne doivent pas bouger)

| # | Nom du test | Ce qu'il vérifie |
|---|---|---|
| 14 | `test_diagnostiquer_conforme_score_4` | Exemple conforme → `POST /api/diagnostiquer` → `score_risque == 4`, `niveau == "Risque faible, mais incomplet"`, `resume == {9, 0, 1, 3, 0}`, `facteur_D ≈ 2.02`, `effort_tranchant_rps_kN ≈ 409`. |
| 15 | `test_diagnostiquer_irregulier_score_54` | Exemple irrégulier → score 54, « Risque modéré », résumé {4, 5, 1, 3, 0}, `facteur_D ≈ 1.29`, coût `total_bas_DH == 113200`, `total_haut_DH == 238600`. |
| 16 | `test_diagnostiquer_etude_partiel` | Exemple `etude` → score 34, coût 0/0 avec note « non évaluable ». |
| 17 | `test_diagnostiquer_sans_modele` | Sans modèle → 409 `aucun_modele`. |
| 18 | `test_parametres_remplit_seulement_none` | Modèle avec `site: "S2"` + envoi `{"site": "S3", "classe_batiment": "III"}` → `site` reste `S2` (ignoré, listé dans `champs_ignores_deja_renseignes`), `classe_batiment` appliquée. |
| 19 | `test_parametres_invalide_atomique` | Envoi `{"zone_acceleration": 9, "site": "S2"}` → 400 `parametre_invalide`, et `site` **non** appliqué (tout ou rien). |
| 20 | `test_parametres_sans_modele` | Sans modèle → 409 `aucun_modele`. |
| 21 | `test_criteres_serialises_fideles` | La réponse diagnostic contient 13 critères avec les 6 champs exacts (`code, nom, statut, detail, source, confiance`) et les statuts attendus (R1–R3 `renseigné` sur le cas conforme). |

### 9.4 Extraction `.rtd` (mock du sous-processus)

| # | Nom du test | Ce qu'il vérifie |
|---|---|---|
| 22 | `test_import_rtd_non_windows_501` | Sur Linux (plateforme du CI) : upload `.rtd` → 501 `extraction_non_disponible`. |
| 23 | `test_import_rtd_sans_signature` | Upload `.rtd` sans signature OLE → 400 `fichier_corrompu` (avant tout job). |
| 24 | `test_job_reussite_mock` | Sous-processus mocké (retour 0 + `modele.json` factice) → 202 puis polling → `termine`, modèle en session, étape `modele_charge`. |
| 25 | `test_job_robot_deja_ouvert_mock` | Sous-processus mocké (retour 3) → polling → `echec`, erreur `robot_deja_ouvert`, modèle précédent conservé. |
| 26 | `test_job_original_modifie_mock` | Sous-processus mocké (retour 2) → `echec`, erreur `original_modifie`. |
| 27 | `test_job_echec_mock` | Sous-processus mocké (retour 1) → `echec`, erreur `extraction_echouee`. |
| 28 | `test_job_inconnu` | `GET /api/jobs/<uuid-inexistant>` → 404 `job_inconnu`. |
| 29 | `test_deuxieme_extraction_refusee` | Job actif mocké (lent) + second import `.rtd` → 409 `extraction_en_cours`. |
| 30 | `test_job_timeout_mock` | Sous-processus mocké qui lève `subprocess.TimeoutExpired` → `echec`, erreur `extraction_timeout`. |

### 9.5 Exports et reset

| # | Nom du test | Ce qu'il vérifie |
|---|---|---|
| 31 | `test_export_pdf_conforme` | Après diagnostic conforme : `GET /api/rapport/pdf` → 200, `Content-Type: application/pdf`, 5 premiers octets `%PDF-`, taille > 1000. |
| 32 | `test_export_tex_sans_placeholder` | `GET /api/rapport/tex` → 200, aucun `<<[A-Z]...>>` dans le contenu. |
| 33 | `test_export_json_diagnostic` | `GET /api/diagnostic.json` → 200, clés `modele, resume, score, niveau, criteres, cout, recommandations`. |
| 34 | `test_export_sans_diagnostic` | Sans diagnostic → 409 `aucun_diagnostic` (les 3 exports). |
| 35 | `test_nouveau_reset` | `POST /api/nouveau` après diagnostic → `/api/etat` redevient `aucun_modele`, modèle et diagnostic à `null`. |
| 36 | `test_nouvel_import_efface_diagnostic` | Diagnostic calculé, puis import d'un autre exemple → diagnostic et coût à `null`, étape `modele_charge`. |

### 9.6 Sécurité / robustesse

| # | Nom du test | Ce qu'il vérifie |
|---|---|---|
| 37 | `test_fichier_trop_gros` | Upload > 100 Mo (mock ou `MAX_CONTENT_LENGTH` réduit en config de test) → 413 `fichier_trop_gros` au format d'erreur unique. |
| 38 | `test_erreur_format_unique` | Une erreur 400 quelconque contient `{"ok": false, "erreur": {"code", "message"}}` et jamais de traceback. |
| 39 | `test_bind_localhost` | La configuration de lancement impose `host == "127.0.0.1"` (test sur la valeur passée à `run`, via mock, ou assertion sur une constante `HOST = "127.0.0.1"` dans `app.py`). |

**Total : 39 tests web + 21 existants = 60 tests attendus en vert à la fin
de la phase E.** Les tests 14–16 sont les garde-fous anti-régression
métier : si un changement de code fait bouger un score, ils échouent
avant la démo.

---

## 10. Risques, replis et script de démo

### 10.1 Risques

| Risque | Probabilité / impact | Réponse (déjà prévue) |
|---|---|---|
| Extraction bloquée (Robot figé, boîte de dialogue) | Moyenne / fort (démo bloquée 3 min) | Timeout 120 s extracteur + 180 s worker (§4.5) ; message `extraction_timeout` ; repli immédiat : exemple JSON (10 s). |
| Robot déjà ouvert par l'utilisateur | Forte / moyen | Détection en < 10 s, erreur claire `robot_deja_ouvert` ; consigne affichée avant l'import (« Fermez Robot avant d'importer un .rtd »). |
| Noms RobotOM incorrects (extraction partielle) | Moyenne / moyen | Chaque échec de lecture donne `None` + avertissement, jamais 0 ; le diagnostic reste lançable (critères « non vérifiable »). Ce n'est pas un échec de la démo : c'est le comportement documenté. |
| Licence Robot absente / DLL introuvable | Faible / fort | 502 `robot_indisponible` avec consigne ; repli : exemples JSON. |
| `.rtd` très gros (> 100 Mo) | Faible / moyen | 413 `fichier_trop_gros` ; consigne : extraire depuis Robot en `.json` via la CLI Tkinter (`test_etude_windows.py`) ou fournir un modèle réduit. |
| Double instance (port 5000 occupé) | Faible / faible | `lancer.bat` détecte et refuse de démarrer une seconde instance (§7.2). |
| Redémarrage serveur pendant la démo | Faible / moyen | État en mémoire perdu → réimporter l'exemple (10 s). Prévoir l'exemple conforme déjà ouvert dans un second onglet ? Non — même état partagé. Prévoir : ne pas redémarrer pendant la démo. |
| Régression des chiffres (score changé par une modification) | Faible / fort | Tests 14–16 (§9.3) + `pytest` complet avant chaque commit. |

### 10.2 Replis (par ordre)

1. **Web en panne → Tkinter** (`python -m sismocheck.app_tk`, conservé
   en v0.3 comme secours, avec l'extraction `.rtd` directe déjà en place).
2. **Robot en panne → exemples JSON** (conforme / irrégulier / etude —
   aucun Robot, aucune licence, fonctionne sur Linux/Mac/Windows).
3. **PDF web en panne → CLI** : `python -m sismocheck.rapport
   exemples/modele_conforme.json -o rapport.pdf` (testé en v0.2).

### 10.3 Script de démo pour le professeur (3 clics, ~3 minutes)

> **Préparation (avant le cours) :** Robot fermé. `lancer.bat` → navigateur
> ouvert sur l'accueil. Onglet de secours : Tkinter prêt, non lancé.

1. **Clic 1 — « Exemple : bâtiment irrégulier »** (accueil).
   Dire : « Voici un R+3 avec des saillies trop grandes et un étage souple.
   Je lance le diagnostic. »
2. **Clic 2 — « Lancer le diagnostic »** (paramètres déjà remplis par
   l'exemple : Za 3, Zv 3, classe III, site S3 — montrer qu'on ne les a pas
   inventés, ils viennent du modèle).
   Montrer : anneau de score **54/100 — Risque modéré**, 5 critères non
   conformes (R5, R7, R9, R10, R11), coût **113 200–238 600 DH**,
   recommandations triées.
3. **Clic 3 — « Télécharger le rapport PDF »**.
   Montrer : le PDF noir et blanc, académique, avec les critères et le coût.
   Dire : « Pré-diagnostic indicatif — il ne remplace pas l'étude complète
   d'un ingénieur agréé. »

**Bonus si le temps le permet (2 minutes de plus) :** importer `etude.rtd`
(Windows + Robot) et montrer que l'extraction travaille sur une copie et
que le diagnostic est honnête (« non vérifiable » là où les données
manquent). Ne pas le faire en premier : c'est le cas le plus risqué
(modèle d'essai, pas un vrai bâtiment).

---

## 11. Contradictions relevées (plan général vs code réel)

Chaque contradiction est tranchée ici. **Ce document gagne** sur les points
1–6 (il est plus précis que le plan général, qui reste valable pour le reste).

### 11.1 « Progression en direct : 54 nœuds, 12 barres » (PLAN_WEB §3, écran 2)

**Contradiction :** l'extracteur CLI ne renvoie aucune progression en cours
de route — il n'imprime que des lignes finales et écrit le JSON à la fin.
Les nombres de nœuds/barres ne sont connus qu'à la fin du job.
**Décision :** la progression affichée est **indicative, par étapes**
(§4.4), avec les nombres affichés uniquement à la fin. L'UI l'indique
explicitement. Alternative rejetée : modifier l'extracteur pour émettre
des événements de progression (touche au code Robot non testé, risque
inutile en v0.3 ; réévaluer en v0.3.1).

### 11.2 Routes d'export (PLAN_WEB §4)

**Contradiction :** le plan général liste `GET /api/rapport.pdf` (singulier)
et ne prévoit pas le `.tex` ni le JSON en endpoints.
**Décision :** trois endpoints distincts (§2.7) :
`GET /api/rapport/pdf`, `GET /api/rapport/tex`, `GET /api/diagnostic.json`.
Motif : `generer_rapport()` produit PDF + TeX ensemble, mais le `.tex`
doit être téléchargeable séparément (compilation Overleaf/XeLaTeX), et le
JSON de diagnostic est l'export historique de Tkinter (compatibilité v0.2).

### 11.3 « PDF identique à celui de v0.2 » (PLAN_WEB §8, point 4)

**Contradiction :** le PDF fpdf2 contient la date du rapport
(`date_rapport` = jour de génération) : deux générations à des dates
différentes ne sont jamais octet-identiques.
**Décision :** le critère devient « **même contenu** (mêmes valeurs,
mêmes critères, même coût) à `date_rapport` fixée ». Le test 31–32 fixe la
date via le paramètre `date_rapport` de `generer_rapport()`.

### 11.4 Clé SHA-256 : `sha256_original` vs `sha256`

**Contradiction (code réel, pas du plan) :** `extracteur_robot.py`
(`main()`) écrit `modele["sha256_original"]`, mais `rapport.py`
(`generer_pdf()`) lit `modele.get("sha256")`. Résultat : le PDF d'un modèle
fraîchement extrait **n'affiche pas** la ligne SHA-256 (le `.tex` non plus
ne l'utilise pas — il n'y a pas de placeholder SHA dans le modèle TeX).
`modele_etude_partiel.json`, lui, contient bien `"sha256"`.
**Décision :** le moteur n'est pas modifié en v0.3. La **couche web
normalise** : `modele["sha256"] = modele.pop("sha256_original")` (§4.7).
À noter pour v0.3.1 : aligner l'extracteur sur `"sha256"` (ou le rapport
sur `"sha256_original"`) — une seule clé partout.

### 11.5 `zone_vitesse` à `None` n'hérite pas de `zone_acceleration`

**Contradiction (code réel, piège) :** dans `diagnostiquer()`,
`zv = m.get("zone_vitesse", m.get("zone_acceleration"))` — si la clé
`zone_vitesse` existe avec la valeur `None` (c'est le cas du JSON produit
par l'extracteur), `.get()` retourne `None` et **n'applique pas** le
repli sur `zone_acceleration`. Un modèle avec `zone_acceleration: 2` et
`zone_vitesse: null` donne R1 « non vérifiable » même si Za est connu.
**Décision :** le web **reproduit** ce comportement (pas de recopie
Za → Zv en douce — ce serait inventer une donnée). L'UI exige donc les
**deux** zones séparément (comme Tkinter) et explique pourquoi
(« Za sert au rapport Za/Zv et au spectre, Zv donne υ pour la formule
F = υ·S·D·I·W/K »). Proposition v0.3.1 (hors périmètre v0.3) : corriger le
moteur pour traiter `None` comme absent (`m.get("zone_vitesse") or
m.get("zone_acceleration")`) — à valider avec l'encadrante, car cela change
R1 pour les modèles partiels.

### 11.6 Coût du chemisage et des voiles : quantités absentes de Robot

**Contradiction :** PLAN_WEB §3 (écran 4) montre un détail de coût avec
chemisage et voiles, mais `cout.py` ne chiffre ces postes que si le modèle
contient `nb_poteaux_a_chemiser` et `surface_voiles_a_ajouter_m2` — deux
quantités que **Robot ne fournit pas** et que l'extracteur ne lit pas.
Avec un modèle extrait, le coût ne contient que l'étude complète.
**Décision :** le web ajoute ces deux quantités comme **champs optionnels**
de l'écran paramètres (§2.5.1), à 0 par défaut, libellés « estimés par
l'utilisateur ». Sans elles, l'écran de coût affiche uniquement l'étude
complète (ou « non évaluable ») — il n'invente pas de quantités.

### 11.7 Timeout : 120 s (plan) vs 180 s (Tkinter)

**Contradiction :** PLAN_WEB §6 annonce « timeout 120 s », mais
`app_tk.py` lance le sous-processus avec `timeout=180` (120 s pour Robot
+ 60 s de marge).
**Décision :** les deux valeurs coexistent et sont documentées (§4.5) :
120 s = limite Robot (`--timeout`), 180 s = limite du sous-processus,
200 s = abandon du polling client. Le plan général n'avait tort que par
simplification.

---

## 12. Questions ouvertes pour l'utilisateur (avec recommandation)

| # | Question | Recommandation | Si autre choix |
|---|---|---|---|
| 1 | **Port :** 5000, ou un autre (ex. 8000) ? | **5000** (convention Flask, plan approuvé). | Changer une constante dans `app.py` + `lancer.bat` ; aucun autre impact. |
| 2 | **Nom du lanceur :** `lancer.bat` sur le Bureau, ou dans le dossier projet ? | **Dans le dossier projet + raccourci sur le Bureau** pointant vers lui (le `.bat` utilise `%~dp0`, il fonctionne depuis un raccourci). | Un seul emplacement : le dossier projet (le raccourci est un confort, pas une obligation). |
| 3 | **Option `--calcul` :** proposer dans l'UI une case « Lancer le calcul Robot sur la copie » ? | **Non en v0.3.** Le dossier exige un consentement explicite et le calcul sur une copie non vérifiée peut être long ; les résultats non calculés restent « non vérifiable », ce qui est honnête. | Si oui : case à cocher décochée par défaut + avertissement explicite + passage de `--calcul` dans la commande (§4.4). Ne pas l'ajouter sans l'accord de l'encadrante. |
| 4 | **Historique des diagnostics :** garder plus d'un diagnostic (liste) ? | **Non en v0.3** (un seul diagnostic à la fois, §5.1). | Si oui : ce n'est plus « pas de base de données » — prévoir un dossier `historique/` avec des JSON horodatés + une page liste. Repousser en v0.4. |
| 5 | **Logo :** le logo SismoCheck (fourni par l'utilisateur, déjà placé dans `sismocheck/web/static/img/logo.png`) doit-il apparaître sur toutes les pages ou seulement sur l'accueil ? | **Toutes les pages** (en-tête, petit format) + accueil en grand. Le designer UI tranche la taille exacte. | Accueil seulement : retirer une ligne du `base.html`. |
| 6 | **Suppression de Tkinter :** le retirer dès v0.3, ou le garder comme secours ? | **Garder en v0.3** (plan approuvé, repli §10.2). Suppression envisagée en v0.4, après une démo web réussie. | Le retirer maintenant : supprimer `app_tk.py` + ses mentions README — perdre le repli n°1 avant la démo. Déconseillé. |
| 7 | **Période T1 :** champ de saisie libre (nombre) ou aide pour la trouver dans Robot ? | **Champ libre + aide** (« Dans Robot : Analyse modale → 1er mode → T1 (s) ») dans l'aide contextuelle de l'écran paramètres. | Champ libre seul : moins d'aide, plus de risque d'erreur de saisie. |

**Aucune de ces questions ne bloque le démarrage de la phase A.**
Les questions 1, 2, 5, 6 sont déjà tranchées par le plan approuvé ;
les questions 3, 4, 7 attendent une réponse avant la phase B (paramètres)
ou la phase D (extraction), pas avant la phase A.

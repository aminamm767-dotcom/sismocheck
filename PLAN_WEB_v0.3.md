# SismoCheck v0.3 — Plan de migration : Tkinter → application web locale (HTML/CSS)

**Objectif :** garder exactement le même moteur RPS 2011, le même extracteur Robot
et le même rapport PDF, mais remplacer l'interface Tkinter par une belle
application web qui tourne en **localhost** (http://127.0.0.1:5000), en **thème
clair / blanc**, pour impressionner le prof à la démo.

**Règle n°1 :** rien ne change dans le calcul. Aucune donnée ne part sur
Internet. L'original `.rtd` n'est jamais ouvert directement.

---

## 1. Choix techniques

| Choix | Décision | Pourquoi |
|---|---|---|
| Backend | **Flask** (Python) | Léger, pas d'étape de build, Jinja intégré, se lance en une commande, compatible avec le code actuel |
| Frontend | HTML + CSS maison + un peu de JS (vanilla) | Aucun framework lourd, aucune dépendance CDN — l'app reste 100 % locale et fonctionne hors-ligne |
| Moteur | Inchangé : `diagnostic.py`, `cout.py`, `rapport.py`, `extracteur_robot.py` | 21 tests existants doivent rester verts ; on ne réécrit pas ce qui est validé |
| Tkinter | Gardé en v0.3 comme secours, marqué « déprécié » | Si le web a un problème le jour de la démo, on peut revenir à `app_tk.py` |
| Stockage | Aucune base de données, état en mémoire + fichiers temporaires | Le diagnostic est une session, pas un compte utilisateur |
| Port | `127.0.0.1:5000`, navigateur ouvert automatiquement | Accessible uniquement depuis ce PC |

**Rejeté :** React / Vue / FastAPI + SPA — trop lourd pour une démo, étape de
build Node, et aucun gain pour 5 écrans. Flask + templates suffit et se
maintient par une équipe de 5 étudiants.

---

## 2. Design system (thème clair)

- **Fond :** blanc `#FFFFFF`, cartes `#FFFFFF`, fond de page `#F6F8FA`
- **Texte :** encre `#1B2A3A`, secondaire `#5B6B7B`
- **Couleurs SismoCheck (reprises de la fiche) :** bleu nuit `#133659` (titres,
  barre latérale), sarcelle `#17716E` (accent, boutons principaux)
- **Statuts :** conforme = vert `#1E7D46`, non conforme = rouge `#C0392B`,
  non vérifiable = ambre `#B7791F`, renseigné = bleu, hors domaine = gris
- **Typographie :** système local (pas de Google Fonts, hors-ligne) —
  titres `Georgia / serif` pour le côté académique, texte `system-ui`,
  chiffres en chasse fixe pour les valeurs (kN, m, DH)
- **Composants :** coins arrondis 12 px, ombres douces, boutons larges,
  badges arrondis, cartes avec icônes, barre de progression, toasts

---

## 3. Les 5 écrans

### Écran 1 — Accueil / tableau de bord
Hero clair : « Pré-diagnostic sismique RPS 2000/2011 », 3 cartes
(Importer → Diagnostiquer → Rapport), rappel « indicatif, ne remplace pas
l'étude d'un ingénieur agréé », accès aux 3 exemples fournis.

### Écran 2 — Import (le plus important pour la démo)
- **Zone drag & drop** : glisser un `.rtd` (Windows) ou un `.json`
- Progression en direct de l'extraction Robot (copie invisible, sans
  sauvegarde) : « Robot en cours… 54 nœuds, 12 barres »
- Résumé du modèle extrait : plan, hauteur, niveaux, surface, cas de charges,
  avertissements (période modale à saisir, saillies inconnues)
- **Changement technique :** le navigateur ne donne pas le chemin du fichier,
  il envoie une copie. Le serveur la traite comme une copie (empreinte
  SHA-256, dossier temporaire) — l'original sur le disque n'est jamais touché.
  C'est la même sécurité qu'avant, adaptée au web.

### Écran 3 — Paramètres RPS
Za (0–4) et Zv (0–4) en cartes cliquables avec υ / Amax affichés,
classe I / II / III, site S1–S5 avec coefficient S — **aucune valeur par
défaut** (comme aujourd'hui : une valeur absente reste absente).
Aide contextuelle : chaque champ explique d'où vient la valeur (tableau RPS,
commune, étude de sol). Champ optionnel : période T1 (depuis Robot).

### Écran 4 — Résultats (l'écran « wow »)
- **Anneau de score** (SVG) : score /100 + niveau de risque en gros
- 4 cartes chiffres : D (tableau 5.3), V_RPS = υ·S·D·I·W/K, V_Robot, ratio
- **Tableau des critères R1–R11** : badge de statut, détail, confiance
  [FAIT] / [HYPOTHÈSE] / [INCERTAIN], filtre par statut, accordéon par critère
- **Coût indicatif** : barre de fourchette basse–haute (DH), détail par poste
  (chemisage, voiles, fondations, étude complète 10 000–25 000 DH),
  note « non évaluable » si trop de critères non vérifiables
- Recommandations numérotées, triées : non-conformités d'abord, puis
  données à compléter

### Écran 5 — Rapport
Aperçu du rapport avant téléchargement, boutons :
**Télécharger le PDF** (fpdf2, noir et blanc), **.tex rempli**,
**diagnostic JSON**. Nom de fichier horodaté.

---

## 4. Architecture

```
navigateur (localhost:5000)
        │  HTTP local uniquement
        ▼
sismocheck/web/app.py        # Flask : routes + API JSON
  ├─ GET  /                  # accueil
  ├─ POST /api/import        # .rtd (Windows) ou .json → modèle
  ├─ GET  /api/extraction/<id>   # progression (polling)
  ├─ POST /api/diagnostiquer # diagnostic.py + cout.py
  ├─ GET  /api/rapport.pdf   # rapport.py (PDF + .tex)
  └─ GET  /api/exemples/<nom>   # conforme / irrégulier / etude
sismocheck/web/templates/    # base.html + 5 pages (Jinja)
sismocheck/web/static/css/   # style.css (thème clair, ~600 lignes)
sismocheck/web/static/js/    # app.js (drag & drop, polling, filtres)
sismocheck/                  # diagnostic, cout, rapport, extracteur : INCHANGÉS
lancer.bat / lancer.sh       # double-clic → venv → Flask → navigateur
```

Lancement : `python -m sismocheck.web.app` (ou `lancer.bat` sur Windows).

---

## 5. Phases de travail

| Phase | Contenu | Livrable | Contrôle |
|---|---|---|---|
| **A. Squelette + design** | Flask, `base.html`, `style.css` (thème clair), navigation, accueil | App qui démarre sur localhost, 1 page propre | Ouvrir http://127.0.0.1:5000, capture d'écran |
| **B. Import + diagnostic** | Drag & drop, upload `.rtd`/`.json`, extraction en tâche de fond + polling, écran paramètres, appel moteur | Parcours complet sans Robot (exemples JSON) | `pytest` 21/21 + test manuel conforme / irrégulier |
| **C. Résultats + coût** | Anneau de score, cartes D / V_RPS, tableau R1–R11 avec filtres, barre de coût, recommandations | Écran résultats comparé au Tkinter actuel, mêmes chiffres | Mêmes scores que v0.2 : conforme 4/100, irrégulier 54/100 |
| **D. Rapport + finitions** | Aperçu rapport, téléchargements PDF/.tex/JSON, exemples, `lancer.bat`, responsive, messages d'erreur clairs | Démo complète en 3 clics | Test Windows + Robot avec `etude.rtd` |
| **E. Validation + docs** | Tests API (`tests/test_web.py`), README + dossier mis à jour, script de démo pour le prof | v0.3 sur GitHub | Checklist de démo, capture des 5 écrans |

**Ordre imposé :** A → B → C → D → E. On ne touche pas au design avant que
le parcours B fonctionne, on ne polit pas avant que les chiffres soient justes.

---

## 6. Risques et réponses

- **Extraction Robot depuis le web :** tâche de fond (thread) + polling, car
  Robot peut prendre 2 minutes. Le navigateur ne se fige jamais.
- **Sécurité du `.rtd` :** la copie uploadée est traitée comme avant (copie
  + SHA-256 + refus si Robot déjà ouvert + timeout 120 s + libération COM).
- **Hors-ligne :** aucune police, icône ou librairie CDN. Tout est local.
- **Démo sans Robot :** les 3 exemples JSON fonctionnent sur n'importe quel
  PC (Linux/Mac/Windows) — le prof peut tester sans licence Robot.

---

## 7. Ce qui ne change pas

- Formule RPS 2011, tableaux Za/Zv, sites, D, drift §8.4, statuts
  (conforme / non conforme / non vérifiable / renseigné / hors domaine)
- Prix = hypothèses à valider, fourchettes uniquement
- Rapport PDF académique noir et blanc (fpdf2 + `.tex` rempli)
- Fiche Diagnostic & Vision (déjà livrée, 3 pages) : untouched

---

## 8. Critères d'acceptation (v0.3 = terminé)

1. ✅ `lancer.bat` → navigateur ouvert, accueil clair, thème blanc (vérifié : `lancer.bat` + `lancer.sh` créés ; serveur testé sur Linux, navigateur à vérifier sur Windows)
2. ✅ Exemple conforme → score 4/100 ; irrégulier → 54/100 (identique à v0.2 — vérifié par API et par tests 14–15)
3. ⏳ `etude.rtd` sur Windows → extraction + diagnostic, mêmes avertissements (NON vérifié ici : extraction mock-testée uniquement ; à tester sur Windows avec un vrai Robot)
4. ✅ PDF téléchargé depuis le web, même contenu à date fixée que celui de v0.2 (vérifié : `%PDF-`, 4 204 octets, mêmes valeurs)
5. ✅ `pytest` : 61 tests verts (21 existants + 40 web, dont 39 du plan + 1 test de pages)
6. ✅ README + dossier mis à jour, Tkinter marqué déprécié (GitHub : à pousser — commit local à faire)

---

## 9. Décisions à valider par l'utilisateur avant de commencer

1. **OK pour Flask + HTML/CSS maison, thème clair ?** (recommandé)
2. **Garder Tkinter en secours en v0.3 ?** (recommandé : oui)
3. **Nom du lancement :** `lancer.bat` sur le Bureau Windows ? (recommandé : oui)
4. **Langue :** interface en français uniquement ? (recommandé : oui, comme le rapport)

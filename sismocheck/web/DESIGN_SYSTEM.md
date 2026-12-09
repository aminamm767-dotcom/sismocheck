# SismoCheck v0.3 — Design System (UI / thème)

> **Version :** 1.0 — 09/12/2026 · **Statut :** prototype statique validé (5 écrans)
> **Référence :** `PLAN_WEB_v0.3.md` (§2–§3) · **Logo officiel :**
> `assets/logo-sismocheck.png` (copie : `sismocheck/web/static/img/logo.png`)
> **Fichiers :** `sismocheck/web/static/css/style.css` · `sismocheck/web/static/js/app.js` ·
> `sismocheck/web/templates/*.html`

---

## 1. Principes

1. **Le logo mène.** Le thème est extrait du logo officiel, pas inventé : bouclier
   bleu nuit = structure et confiance ; onde sismique rouge = signal, risque,
   action. Tout le reste est neutre et clair.
2. **Clair, jamais sombre.** Fond de page gris très clair, cartes blanches.
   Aucun fond bleu nuit ou rouge étendu — le rouge ne sert qu'en accent.
3. **Zéro dépendance externe.** Aucune police Google, aucun CDN, aucune image
   distante : l'application tourne hors-ligne, sur localhost, et aucune donnée
   ne quitte la machine.
4. **Le chiffre d'abord.** La démo se joue sur l'écran Résultats : score,
   D, V_RPS, critères et coût doivent être lisibles à 2 mètres (projecteur).
5. **Honnêteté visuelle.** Un critère « non vérifiable » n'est jamais affiché
   comme un succès ; une donnée manquante n'est jamais masquée.

---

## 2. Couleurs — palette mesurée sur le logo

Mesure : quantification des pixels de `logo-sismocheck.png` (hors fond blanc).
Les deux masses dominantes sont le bleu nuit du bouclier (≈ `#001030`–`#002050`)
et le rouge de l'onde (≈ `#D00010`).

### 2.1 Couleurs de marque

| Jeton | Hex | Usage |
|---|---|---|
| `--navy` | `#0A2540` | **Couleur principale.** Titres, navigation active, boutons secondaires, anneau de fond, texte des cartes. |
| `--navy-deep` | `#061A30` | Survols navy, journal d'extraction (fond du `.log`), toasts. |
| `--navy-mid` | `#3D5A80` | Bordures fortes, contour de la dropzone, icônes. |
| `--navy-soft` | `#E8EEF4` | Fonds bleu très clair : survols, résumé des paramètres, fond de l'anneau. |
| `--red` | `#D5001C` | **Accent.** Onde sismique, bouton d'action principale, étape courante du stepper, remplissage de la progression. Jamais en fond étendu. |
| `--red-dark` | `#A80014` | Rouge **texte** (liens, titres d'alerte, badges) — contraste 7,85:1 sur blanc. |
| `--red-soft` | `#FDECEF` | Fonds d'alerte et de badge rouge, carte de paramètre sélectionnée. |
| `--red-line` | `#F3B8BF` | Bordures rouge clair. |

### 2.2 Neutres (thème clair)

| Jeton | Hex | Usage |
|---|---|---|
| `--bg` | `#F6F8FA` | Fond de page. |
| `--surface` | `#FFFFFF` | Cartes, panneaux, modales, en-tête. |
| `--ink` | `#1B2A3A` | Texte principal (14,59:1 sur blanc). |
| `--ink-2` | `#43566B` | Texte secondaire. |
| `--ink-3` | `#6B7D90` | Aide, légendes, texte discret. |
| `--line` | `#DFE6EC` | Bordures fines. |
| `--line-strong` | `#C3CFDA` | Bordures de champs et de boutons. |

### 2.3 Écart par rapport au plan (décision de design)

> **Le sarcelle `#17716E` du plan est abandonné.** Trois couleurs d'accent
> (navy + rouge du logo + sarcelle) se disputaient l'attention et le sarcelle
> n'existe nulle part dans le logo. Le rouge du logo reprend son rôle
> (action principale, risque, progression) et le navy tout le reste. Si le
> professeur demande une troisième couleur, elle devra venir d'une déclinaison
> du navy, pas d'une nouvelle teinte.

---

## 3. Typographie (polices système uniquement)

| Rôle | Pile | Usage |
|---|---|---|
| Titres / affichage | `Georgia, "Times New Roman", serif` | `h1` (32 px), `h2` (22 px), nom de marque. Côté académique, cohérent avec le rapport LaTeX. |
| Interface | `system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif` | Corps 15 px / 1,55, boutons, tableaux, formulaires. |
| Chiffres | `ui-monospace, "Cascadia Mono", "SF Mono", Consolas, monospace` | Classe `.num` : scores, kN, m, DH, codes R1–R11. Chiffres tabulaires alignés. |

**Règles :** pas de Google Fonts (hors-ligne obligatoire). Titres en navy,
jamais en rouge. Les valeurs numériques sont toujours en monospace, avec
l'espace fine insécable française (`113 200 DH` via `toLocaleString("fr-FR")`).

---

## 4. Couleurs de statut (critères R1–R11)

| Statut | Texte | Fond | Bordure | Badge |
|---|---|---|---|---|
| Conforme | `#177245` | `#E6F4EC` | `#BFE3CD` | `.badge-ok` — point vert |
| Non conforme | `#A80014` (rouge logo) | `#FDECEF` | `#F3B8BF` | `.badge-bad` — point rouge |
| Non vérifiable | `#8A5A00` | `#FFF4D6` | `#F0D48A` | `.badge-warn` — point ambre |
| Renseigné | `#0A4D8C` | `#E8F0FA` | `#BCD4EE` | `.badge-info` — point bleu |
| Hors domaine | `#5B6B7B` | `#EEF1F4` | `#D5DCE3` | `.badge-muted` — point gris |

**Pourquoi le rouge pour « non conforme » :** c'est le rouge du logo, donc
le rouge du risque sismique — cohérent avec l'onde. Les lignes « non conforme »
du tableau ont en plus un fond `#FFF7F8` (`.row-bad`).

**Contrastes mesurés (WCAG AA, texte normal ≥ 4,5:1) :**
navy/blanc 15,54 · rouge foncé/blanc 7,85 · vert/blanc 5,95 · ambre/blanc 5,93 ·
bleu info/blanc 8,56 · blanc/rouge 5,46 · blanc/navy 15,54 · texte discret/blanc 5,48.
Tous les couples utilisés sont conformes AA.

**Confiance :** pastille `.tag-conf` — `FAIT` (fond navy clair), `INCERTAIN`
(fond ambre clair). `[HYPOTHÈSE à valider]` s'affiche dans le détail du critère
et dans la note de coût, jamais comme un badge.

---

## 5. Espacement, rayons, ombres

- **Échelle d'espacement :** base 8 px (`--space`). Marges de section 32 px,
  gouttière de grille 16 px, padding de carte 20 px, padding de bouton 11 × 20 px.
- **Rayons :** cartes et panneaux 12 px (`--radius`), champs et petits boutons
  8 px, badges et chips 999 px (pilule).
- **Ombres :** `--shadow` (carte au repos : 1 px + 16 px, navy à 6 %) ;
  `--shadow-lg` (survol de carte-lien, modale : 12–32 px, navy à 10 %).
- **Conteneur :** largeur max 1120 px, padding latéral 24 px. Responsive :
  4 → 2 colonnes à 1024 px, 1 colonne et navigation masquée à 720 px
  (la démo se fait sur portable, minimum 1024 px).

---

## 6. Spécification des composants

### 6.1 En-tête (`.topbar`, sticky)
Blanc, bordure basse `#DFE6EC`. À gauche : logo (hauteur 46 px, jamais
redimensionné en largeur) + nom « SismoCheck » (Georgia 19 px, navy) +
sous-titre 12 px gris. Au centre-droit : navigation (Accueil, Importer,
Paramètres, Résultats, Rapport) ; la page courante a un fond navy, texte blanc
(`aria-current="page"`). À droite : pastille « ● Local · Hors-ligne »
(fond navy clair, point rouge). Hauteur totale ≈ 66 px.

### 6.2 Stepper (`.stepper`, 5 étapes)
Liste horizontale : Accueil → Importer → Paramètres → Résultats → Rapport.
Numéro dans un cercle 26 px au-dessus d'un trait de 3 px.
- **Fait** (`done`) : cercle + trait navy, coche ✓.
- **Courant** (`current`) : cercle bordure rouge, trait rouge, halo rouge clair.
- **À venir** : gris. L'étape courante est en rouge foncé, les autres en gris.

### 6.3 Hero (accueil, `.hero`)
Carte blanche, padding 36 px, filigrane SVG de l'onde sismique rouge à 18 %
d'opacité en bas à droite (décoratif, `aria-hidden`). Eyebrow rouge en
capitales espacées (« FSTG Marrakech · Génie Civil GC3 »), titre Georgia 32 px
navy, texte d'introduction 17 px max 640 px. Deux boutons : principal rouge
« Importer un modèle Robot → », fantôme « Voir un exemple de résultat ».
En dessous : 3 cartes cliquables (Importer / Diagnostiquer / Rapport) avec
icône 44 px sur fond navy clair (rouge clair pour la 3ᵉ), puis 3 cartes
exemples avec badge de score, puis l'alerte ambre « pré-diagnostic indicatif ».

### 6.4 Zone drag & drop (`.dropzone`)
Bordure pointillée 2 px navy moyen, fond blanc, padding 40 px, centrée,
curseur pointeur, focus clavier (`tabindex="0"`, Entrée/Espace ouvre le
sélecteur). Survol / `dragover` : bordure rouge + fond rouge très clair.
Contient : icône ⇪ 40 px, titre 17 px navy, aide grise, mention
« Robot doit être fermé avant l'extraction ». L'`<input type="file">` est
masqué visuellement (accept `.rtd,.json`).

### 6.5 Barre de progression + journal (`.progress`, `.log`)
Barre 10 px, fond navy clair, remplissage rouge animé (transition 0,3 s),
libellé « Extraction Robot en cours… » + pourcentage monospace.
Journal monospace 12,5 px sur fond navy profond, texte `#CFE0F0`, lignes
« · Copie du fichier… », « ✓ Extraction terminée — Robot fermé… ».
Étapes affichées (prototype) : copie → SHA-256 → Robot invisible →
nœuds/barres → géométrie → résultats → fermeture. Le backend remplacera
cette simulation par le polling `GET /api/extraction/<id>` (voir §8).

### 6.6 Cartes de paramètres (`.choice-card`)
Grille de 5 (Za, Zv, site) ou 3 (classe) cartes blanches, bordure 2 px.
Valeur en Georgia 24 px navy, sous-valeur 12,5 px grise
(ex. Za 2 → « Amax 0,10 g », Zv 2 → « υ 0,10 m/s », S2 → « S = 1,2 »).
Sélection (`aria-pressed="true"`) : bordure rouge + fond rouge très clair +
ombre rouge, valeur en rouge foncé. Survol : bordure navy moyen.
En dessous : bande récapitulative navy clair
(« Paramètres choisis : Za — · Zv — · Classe — · Site — ») et bouton
« Lancer le diagnostic » **désactivé tant que les 4 groupes ne sont pas choisis**
— c'est la règle « aucune valeur par défaut » rendue visible.
Champ optionnel T1 : nombre 0–2 s, pas 0,01, largeur 220 px.
Bouton « Aide » : modale expliquant l'origine de chaque valeur
(décrets, tableaux RPS, étude géotechnique).

### 6.7 Anneau de score (`.score-ring`, SVG)
Cercle 180 px, rayon 80, trait 14 px, fond navy clair, arc coloré animé
(`stroke-dashoffset`, 0,8 s). Centre : score monospace 44 px navy + « /100 »
20 px gris + « score de risque ». En dessous : niveau en gras 17 px et
compteurs « 9 conforme(s) · 0 non conforme(s) · … ».
**Couleur de l'arc selon le score :** < 25 vert `#177245` ; 25–50 ambre
`#B7791F` ; > 50 rouge `#A80014`. (Conforme 4/100 → vert ; irrégulier 54/100 →
rouge ; etude 34/100 → ambre.)

### 6.8 Cartes KPI (`.kpi`)
Quatre cartes : D (tableau 5.3), V_RPS = υ·S·D·I·W/K, V_Robot, T.
Libellé 12,5 px capitales grises, valeur monospace 26 px navy,
sous-texte 13 px (ex. « W = 5 900 kN · K = 3,5 (portiques ND2) »).
Valeur absente → « — » + sous-texte expliquant le manque (jamais 0).

### 6.9 Tableau des critères (`table.criteria`)
En-têtes 12,5 px capitales grises sur fond `#F6F8FA`. Colonnes :
Code (monospace gras navy, 70 px) · Critère (nom gras navy + détail gris
13,5 px + `<details>` « Référence RPS 2011 ») · Statut (badge) · Confiance
(pastille). Ligne « non conforme » : fond `#FFF7F8`. Survol de ligne `#FBFCFE`.
**Filtres** (`.chip`) : Tous / Conformes / Non conformes / Non vérifiables /
Renseignés / Hors domaine — pilule blanche, sélectionnée = fond navy, texte blanc.
État vide : « Aucun critère avec ce statut dans ce diagnostic. »

### 6.10 Barre de coût (`.cost-bar` + `table.postes`)
Total monospace 28 px navy (« 113 200 DH – 238 600 DH ») + mention
« fourchette indicative, HT — jamais un devis contractuel ».
Barre 14 px : segment dégradé navy → rouge positionné sur une échelle
0–300 000 DH, libellés aux extrémités. Tableau des postes : Poste / Quantité /
Bas / Haut (nombres alignés à droite), pied « Total indicatif ».
**Cas non évaluable :** pas de barre — alerte ambre
« Coût non évaluable. Aucune non-conformité détectée, mais N critère(s)
non vérifiable(s) : coût non évaluable tant que le modèle n'est pas complété. »
Note sous le tableau : « Estimation indicative, fourchette large.
Prix [HYPOTHÈSE à valider] par devis au Maroc. »

### 6.11 Recommandations (`.reco-list`)
Liste numérotée, compteur dans un cercle 30 px. Ordre imposé : non-conformités
d'abord (« Corriger », cercle rouge), puis données à compléter (« Compléter »,
cercle ambre), puis validation par un ingénieur agréé. Séparateurs fins entre
les items, pas de puces.

### 6.12 Boutons (`.btn`)
- **Principal** (`.btn-primary`) : fond rouge `#D5001C`, texte blanc,
  survol rouge foncé. Réservé à l'action principale de l'écran
  (Importer, Lancer le diagnostic, Télécharger le PDF). Un seul par écran.
- **Navy** (`.btn-navy`) : fond navy, texte blanc — actions secondaires fortes.
- **Fantôme** (`.btn-ghost`) : fond blanc, bordure grise, texte navy —
  navigation, exemples, retours. Survol : bordure navy + fond navy clair.
- **Grand** (`.btn-lg`) : 14 × 28 px, 16 px. **Désactivé :** opacité 0,45.
- Focus visible partout : contour rouge 3 px + décalage 2 px.

### 6.13 Toasts, modales, alertes, états vides
- **Toast** (`.toast`) : bas centré, fond navy profond, texte blanc,
  apparaît 3,2 s, `role="status"`. Ex. « Extraction réussie : modèle chargé. »
- **Modale** (`.modal-backdrop` + `.modal`) : fond assombri navy à 55 %,
  carte blanche max 520 px, fermeture par bouton, clic hors carte ou Échap.
  `role="dialog"`, `aria-modal="true"`.
- **Alertes** (`.alert`) : info (bleu), avertissement (ambre), erreur (rouge),
  succès (vert) — bordure + fond clair + texte foncé assorti.
- **État vide** (`.empty`) : centré, icône 44 px, texte gris
  (« Aucun critère avec ce statut… », « Glissez votre fichier… »).
- **Erreur d'extraction :** modale/alerte rouge avec la raison exacte
  (« Robot est déjà ouvert. Fermez-le puis réessayez. ») + commande de secours.

### 6.14 Aperçu du rapport (`.report-preview`)
Fausse page A4 : bordure grise, ombre large, padding 48 × 56 px, police
serif, titre centré, filet navy 2 px, tableau à bordures grises
(en-tête `#EEE`). Reproduit le rapport réel (fpdf2, noir et blanc, 3 pages)
pour que le professeur voie le document avant de le télécharger.

### 6.15 Pied de page (`.footer`)
Bordure haute, fond blanc, texte 13 px gris centré : équipe (5 noms),
encadrante, « Application locale — aucune donnée envoyée sur Internet ».

---

## 7. Écrans — contenu exact

| Écran | Fichier | Contenu |
|---|---|---|
| 1 Accueil | `templates/accueil.html` | Hero + 3 cartes étapes + 3 cartes exemples + alerte indicative. |
| 2 Import | `templates/import.html` | Dropzone + progression + journal + résumé du modèle (plan, hauteur, niveaux, surface, nœuds/barres, cas) + avertissements + 3 boutons exemples. |
| 3 Paramètres | `templates/parametres.html` | Cartes Za (0–4, Amax), Zv (0–4, υ), Classe (I/II/III, I), Site (S1–S5, S), champ T1, récapitulatif, bouton désactivé, modale d'aide. |
| 4 Résultats | `templates/resultats.html` | Anneau + 4 KPI + paramètres + tableau R1–R11 avec filtres + coût + recommandations. Bascule Conforme / Irrégulier / etude.rtd. |
| 5 Rapport | `templates/rapport.html` | 3 boutons de téléchargement + aperçu du rapport (tableau des 5 non-conformités de l'exemple irrégulier + coût). |

Tout le texte est en français, avec la terminologie exacte du projet
(RPS 2000/2011, Za/Zv, υ, S, D, K, V_RPS, drift §8.4, θ). Aucun *lorem ipsum*.

---

## 8. Données de démonstration (prototype statique)

`static/js/app.js` contient `DEMO` : les sorties **exactes** du moteur v0.2
(`diagnostic.py` + `cout.py`) pour les trois exemples, vérifiées par exécution :
- **Conforme** : score 4/100, « Risque faible, mais incomplet », D = 2,02,
  V_RPS = 409 kN, V_Robot = 420 kN, 9 conformes / 0 non conformes /
  1 non vérifiable (R6) / 3 renseignés, coût non évaluable.
- **Irrégulier** : score 54/100, « Risque modéré », D = 1,29, V_RPS = 597 kN,
  V_Robot = 900 kN, 4 / 5 / 1 / 3, coût 113 200 – 238 600 DH
  (chemisage 12 ml : 9 600–18 000 ; voiles 30 m² : 36 000–66 000 ;
  fondations 144 m² : 57 600–129 600 ; étude : 10 000–25 000).
- **etude.rtd** : score 34/100, 2 / 0 / 11 / 0, D et V_RPS absents (« — »),
  coût non évaluable.

Le développeur backend remplacera `DEMO.*` par les appels API Flask
(`POST /api/diagnostiquer`, `GET /api/rapport.pdf`, polling
`GET /api/extraction/<id>`) **sans toucher au rendu** : les fonctions
`renderResultats()`, `renderCriteres()`, `renderCout()` prennent déjà
un objet de données en entrée. La simulation d'extraction de l'écran Import
(étapes minutées en JS) sera remplacée par la progression réelle.

---

## 9. Accessibilité et responsive

- Contrastes AA vérifiés (§4). Focus visible rouge 3 px sur tous les
  contrôles. Navigation au clavier : dropzone activable (Entrée/Espace),
  cartes de paramètres = vrais `<button>` avec `aria-pressed`,
  filtres = `aria-pressed`, modales fermables à Échap, `aria-live` sur
  le journal et les toasts, `role="progressbar"` sur la progression,
  `aria-current="page"` sur la navigation.
- Responsive : 1120 px max ; à 1024 px les grilles 4 → 2 colonnes et
  l'en-tête de résultats passe en 1 colonne ; à 720 px 1 colonne,
  navigation masquée, stepper réduit aux numéros.
- Aucune information portée uniquement par la couleur : chaque statut a
  un libellé texte, chaque score a un niveau en toutes lettres.

---

## 10. Fichiers livrés

```
sismocheck/web/
  DESIGN_SYSTEM.md                 # ce document
  README.md                        # ouverture du prototype + branchement Flask
  templates/
    base.html                      # gabarit Jinja commun (Flask)
    accueil.html                   # écran 1 — autonome, ouvrable tel quel
    import.html                    # écran 2 — autonome
    parametres.html                # écran 3 — autonome
    resultats.html                 # écran 4 — autonome
    rapport.html                   # écran 5 — autonome
  static/
    css/style.css                  # thème complet (jetons §2–§5, composants §6)
    js/app.js                      # rendu + interactions + données DEMO (§8)
    img/logo.png                   # logo officiel (copie locale)
```

**Moteur intact :** `diagnostic.py`, `cout.py`, `rapport.py`,
`extracteur_robot.py`, `app_tk.py` et les tests n'ont pas été modifiés
(`git status` : seuls des fichiers nouveaux sous `sismocheck/web/`,
`assets/` et les plans). Tests : `pytest` 21/21.

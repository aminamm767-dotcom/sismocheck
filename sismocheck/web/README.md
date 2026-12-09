# SismoCheck v0.3 — Interface web (prototype statique)

Prototype des 5 écrans de la future application Flask, thème clair piloté par
le logo officiel (bleu nuit `#0A2540` + rouge `#D5001C`). Voir le système
complet dans [`DESIGN_SYSTEM.md`](DESIGN_SYSTEM.md).

## Ouvrir le prototype (sans serveur, sans Flask)

```bash
cd sismocheck/web/templates
# double-cliquer sur accueil.html, ou :
python3 -m http.server 8123 --directory ..
# puis ouvrir http://127.0.0.1:8123/templates/accueil.html
```

Les 5 écrans sont des fichiers autonomes (chemins relatifs `../static/...`),
ouvrables directement dans un navigateur. Aucune ressource externe :
tout est local (polices système, logo local, JS vanilla).

## Parcours de démo (3 minutes, sans Robot)

1. **Accueil** — cliquer « Voir un exemple de résultat ».
2. **Résultats** — l'exemple irrégulier s'affiche : score 54/100, anneau rouge,
   D = 1,29, V_RPS = 597 kN, 5 non-conformités, coût 113 200 – 238 600 DH.
   Basculer vers « Conforme · 4/100 » et « etude.rtd · 34/100 » en haut de page ;
   tester les filtres du tableau R1–R11.
3. **Import** — cliquer « Exemple conforme » : la simulation d'extraction
   Robot défile (copie, SHA-256, Robot invisible, géométrie), puis le résumé
   du modèle apparaît.
4. **Paramètres** — choisir Za, Zv, classe, site : le bouton
   « Lancer le diagnostic » ne s'active qu'une fois les 4 groupes choisis
   (aucune valeur par défaut).
5. **Rapport** — aperçu du document + boutons de téléchargement
   (démonstration : les fichiers seront générés par le backend Flask).

## Branchement Flask (v0.3 — fait)

- `templates/base.html` est le gabarit Jinja commun : chaque écran Flask
  l'étend et ne redéfinit que les blocs `title` / `content` ; les chemins
  sont `url_for('static', ...)` et `url_for('<page>')`.
- `static/js/app.js` : l'objet `DEMO` a été remplacé par les appels API
  (`POST /api/exemples/<nom>`, `POST /api/import`, `POST /api/diagnostiquer`,
  polling `GET /api/jobs/<id>`, exports `GET /api/rapport/pdf|tex`,
  `GET /api/diagnostic.json`). La page Résultats est rendue côté serveur
  (Jinja) ; le JS ne gère plus que les interactions (filtres, dropzone,
  cartes de paramètres, modales, toasts).
- Lancement : `python -m sismocheck.web.app` (ou `lancer.bat` / `lancer.sh`).
- Ne pas modifier `diagnostic.py`, `cout.py`, `rapport.py`,
  `extracteur_robot.py` : le moteur est validé (pytest 61/61 en v0.3).

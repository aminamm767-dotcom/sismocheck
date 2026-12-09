# SismoCheck — Pré-diagnostic sismique simplifié (RPS 2000/2011, Maroc)

Application locale (Windows) qui analyse un fichier Robot Structural Analysis (`.rtd`),
vérifie les critères RPS 2000/2011 applicables, donne un niveau de risque,
une estimation indicative du coût de mise en conformité, et un rapport.

**Local uniquement, sans envoi de données sur Internet.**

Projet d'entrepreneuriat / innovation, FSTG Marrakech, Génie Civil GC3.
Équipe : Hassine Mohammed Amine, Omar El Messioui, Aassem Saoud,
Lachgar Abdrazak, Yassmine Bousseta. Encadrante : Ghatay Khadija.

## État du projet — à lire avant d'utiliser

- ✅ Moteur de diagnostic (pur Python) : testé, `pytest` 7/7.
- ✅ Sécurité fichiers : copie + empreinte SHA-256 / taille / date, jamais l'original,
  refus si Robot déjà ouvert, timeout réel, libération COM.
- ⚠️ Extracteur Robot : **non testé sur un vrai Robot** (développé et testé sous Linux).
  Il ne lit pour l'instant que des comptages (nœuds, barres, cas). Période, niveaux,
  effort tranchant et saillies restent `None` tant que la lecture des résultats
  n'est pas écrite.
- ⚠️ Rapport PDF : **pas encore généré**. Le modèle LaTeX est dans `rapport/`,
  rien ne le remplit pour l'instant. L'interface exporte un JSON du diagnostic.
- ⚠️ Grille RPS : certains seuils sont marqués `[INCERTAIN]` dans le code et le
  dossier (déplacement inter-étages, formule exacte de D, sites RPS 2011).
  Les prix sont des `[HYPOTHÈSE à valider]` par devis au Maroc.
- Le moteur ne rend jamais « conforme » par défaut : une donnée manquante
  donne « non vérifiable ». Ce pré-diagnostic est indicatif et ne remplace
  pas l'étude complète d'un ingénieur agréé.

Le détail complet (phases 0 à 9, sources, limites, points à revoir avec
l'encadrante) est dans [`DOSSIER_PHASES.md`](DOSSIER_PHASES.md).

## Arborescence

```
sismocheck/
  diagnostic.py        # moteur RPS R1-R9 (pur Python, testable sans Robot)
  cout.py              # estimateur de coût indicatif (fourchette basse/haute)
  extracteur_robot.py  # Windows uniquement : copie + Robot COM invisible
  app_tk.py            # interface locale Tkinter
tests/
  test_diagnostic.py   # cas conforme / irrégulier / incomplet
  test_securite.py     # copie, empreinte, timeout (Linux, sans Robot)
exemples/
  modele_conforme.json
  modele_irregulier.json
  modele_etude_partiel.json   # extrait de etude.rtd (sans Robot), champs manquants = null
rapport/
  rapport_modele.tex   # modèle LaTeX académique, français, noir et blanc
test_etude_windows.py  # test Windows d'un .rtd : extraction + diagnostic
```

## Installation

```bash
# Linux (moteur + tests uniquement, pas d'extraction Robot)
python3 -m pytest tests/ -q

# Windows (extraction Robot)
pip install pythonnet pytest
# Robot Structural Analysis Professional 2022+ + licence Autodesk requise
```

## Utilisation

```bash
# 1. Extraire un modèle depuis un .rtd (Windows uniquement, sur une copie)
python -m sismocheck.extracteur_robot etude.rtd -o modele.json

# 2. Lancer l'interface (choisir le .json, saisir zone / classe / site, lancer)
python -m sismocheck.app_tk

# 3. Tester un .rtd de bout en bout (Windows)
python test_etude_windows.py etude.rtd
```

L'extracteur refuse de démarrer si Robot est déjà ouvert, n'ouvre jamais
l'original (copie dans un dossier temporaire, empreinte avant/après),
ne sauvegarde jamais, et ne lance `Calculate()` que si on le demande
explicitement (`--calcul`).

## Tests

```bash
python3 -m pytest tests/ -q
# 7 passed : 3 diagnostic + 4 sécurité
```

## Licence

MIT — voir [`LICENSE`](LICENSE).

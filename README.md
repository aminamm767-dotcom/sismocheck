# SismoCheck — Pré-diagnostic sismique simplifié (RPS 2000/2011, Maroc)

Application locale (Windows) qui analyse un fichier Robot Structural Analysis (`.rtd`),
vérifie les critères RPS 2000/2011 applicables, donne un niveau de risque,
une estimation indicative du coût de mise en conformité, et un rapport.

**Local uniquement, sans envoi de données sur Internet.**

Projet d'entrepreneuriat / innovation, FSTG Marrakech, Génie Civil GC3.
Équipe : Hassine Mohammed Amine, Omar El Messioui, Aassem Saoud,
Lachgar Abdrazak, Yassmine Bousseta. Encadrante : Ghatay Khadija.

## État du projet — à lire avant d'utiliser

- ✅ Moteur de diagnostic RPS 2011 (pur Python) : testé, `pytest` 21/21.
  Formule corrigée F = υ·S·D·I·W/K (éq. 6.1), D tableau 5.3, sites
  S1=1,0 / S2=1,2 / S3=1,4 / S4=1,8, drift §8.4 (K·Δel ≤ 0,007·h / 0,010·h),
  Δg ≤ 0,004·H, stabilité θ ≤ 0,10. Sources secondaires concordantes ;
  texte officiel à relire avant remise au prof.
- ✅ Sécurité fichiers : copie + empreinte SHA-256 / taille / date, jamais l'original,
  refus si Robot déjà ouvert, timeout réel, libération COM.
- ✅ Rapport PDF : **généré** (`sismocheck/rapport.py`, fpdf2, sans LaTeX
  installé) + `.tex` rempli depuis le modèle. Bouton dans l'interface.
- ⚠️ Extracteur Robot : **non testé sur un vrai Robot** (développé et testé sous Linux).
  Il lit maintenant coordonnées des nœuds → plan, hauteur, niveaux, surface,
  réactions (effort tranchant) et déplacements (cas sismique) — testé avec un
  mock Robot. Période modale : **non lue automatiquement** (noms RobotOM non
  validés) → à saisir depuis l'analyse modale Robot ; le moteur l'estime par
  §6.3 quand le système est connu. Saillies : non calculables depuis la seule
  boîte englobante → restent `None` (à saisir).
- ⚠️ Prix : repères web ajoutés (étude villa 150 m² : 10 000–25 000 DH ;
  béton B25 : 708–917 DH/m³ HT ; acier HA : 7,5–8,34 DH/kg) mais toujours
  `[HYPOTHÈSE à valider]` par 2–3 devis au Maroc. Chemisage : aucun repère
  public trouvé.
- Le moteur ne rend jamais « conforme » par défaut : une donnée manquante
  donne « non vérifiable ». Ce pré-diagnostic est indicatif et ne remplace
  pas l'étude complète d'un ingénieur agréé.

Le détail complet (phases 0 à 9, sources, limites, points à revoir avec
l'encadrante) est dans [`DOSSIER_PHASES.md`](DOSSIER_PHASES.md).

## Arborescence

```
sismocheck/
  diagnostic.py        # moteur RPS 2011 R1-R11 (pur Python, testable sans Robot)
  cout.py              # estimateur de coût indicatif (fourchette basse/haute)
  extracteur_robot.py  # Windows uniquement : copie + Robot COM invisible
  rapport.py           # rapport PDF (fpdf2) + .tex rempli
  app_tk.py            # interface locale Tkinter (Za/Zv, PDF)
tests/
  test_diagnostic.py   # cas conforme / irrégulier / incomplet + D, V_RPS, hors domaine
  test_securite.py     # copie, empreinte, timeout (Linux, sans Robot)
  test_extracteur.py   # géométrie des nœuds + mock Robot (réactions/déplacements)
  test_rapport.py      # .tex rempli sans <<...>> + PDF généré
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

# 1b. Générer le rapport PDF d'un modèle JSON (tous OS)
python -m sismocheck.rapport exemples/modele_conforme.json -o rapport.pdf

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
# 21 passed
```

## Licence

MIT — voir [`LICENSE`](LICENSE).

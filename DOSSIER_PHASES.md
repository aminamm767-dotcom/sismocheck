# SismoCheck — Dossier autonome, phases 0 à 9

Application locale Windows:.rtd Robot → copie → extraction COM invisible → grille RPS 2000/2011 → diagnostic + coût indicatif → rapport PDF LaTeX (français, noir et blanc). Local, sans Internet.
Équipe: Hassine Mohammed Amine, Omar El Messioui, Aassem Saoud, Lachgar Abdrazak, Yassmine Bousseta — FSTG Marrakech, Génie Civil GC3, encadrante Ghatay Khadija.

Convention: **[FAIT]** = vérifié par une source citée. **[HYPOTHÈSE à valider]** = meilleure hypothèse raisonnable, à confirmer. **[INCERTAIN]** = non vérifiable ici, avec la méthode de vérification. Aucun article RPS, coefficient ou nom d'API n'est inventé: quand ce n'est pas confirmé, c'est écrit.

---

## Phase 0 — Cadrage

**Questions:** 1) Quel bâtiment V1? 2) Qui utilise l'outil? 3) Qu'est-ce qui est hors périmètre? 4) Qu'est-ce qu'un succès V1? 5) Quelles données d'entrée minimales?
**Réponses:**
- Périmètre V1 **[FAIT, décision d'équipe]**: bâtiments R+1 à R+4, béton armé, contreventement par portiques et/ou voiles, hauteur ≤ 60 m, période ≤ 2 s (sinon méthode statique équivalente non applicable, voir Phase 3).
- Utilisateurs: petits bureaux d'études et ingénieurs structure indépendants, qui ont déjà Robot et un.rtd. Ils lisent le rapport, ils ne délèguent pas leur responsabilité à l'outil.
- Hors périmètre: acier, bois, maçonnerie porteuse seule, terre (RPCTerre), bâtiments > R+4, ouvrages classe I (hôpitaux…), calcul de ferraillage, vérification des fondations au sens géotechnique, devis contractuel.
- Succès V1: ouvrir un.rtd réel sans le modifier, sortir un diagnostic lisible en < 5 min, avec chaque critère sourcé.
**Livrable:** ce cadrage + `exemples/modele_conforme.json` (cas de référence).
**Contrôle:** périmètre relu contre la fiche Diagnostic & Vision (3 pages, FSTG GC3). Cohérent.
**Passage:** périmètre figé. On vérifie maintenant qu'on peut piloter Robot sans toucher à l'original.

## Phase 1 — Faisabilité Robot

**Questions:** 1) Comment piloter Robot en Python? 2) Quelles versions? 3) Invisible, vraiment? 4) Lire le modèle et les résultats? 5) Alternatives si l'API ne suffit pas?
**Réponses:**
- **[FAIT]** Robot s'expose en COM via `Interop.RobotOM.dll`, classe `RobotApplication`, avec `pythonnet` (`clr.AddReference(...)`, `import RobotOM`) — forum Autodesk, exemple RSA 2023: `app = rbt.RobotApplication(); app.Visible = 1; app.Project.New(...)`, puis `structure.Nodes.Create(1, 0.0, 0.0, 0.0)`. Pour l'invisible, on met `Visible = 0` / `Interactive = 0` — **[INCERTAIN]**: la valeur exacte acceptée (0 / False) est à tester sur la version installée.
- **[FAIT]** Un wrapper non officiel existe, `pyrobotstructural` (PyPI): Windows, Robot 2018+, `pip install pyrobotstructural`, `initialize(dll_path)`, `RobotApp()`, facades `model / loads / query / view`, `calculate()`. Utile comme plan B, pas comme dépendance unique.
- Versions: **[HYPOTHÈSE à valider]** Robot 2022+ (2023/2024/2026 testés par la communauté). Licence Autodesk obligatoire, poste Windows, Python 3.11+ (pythonnet) — le wrapper PyPI annonce Python 3.14+, à vérifier.
- **[INCERTAIN]** Noms exacts: `Project.Open()`, `Structure.Nodes/Bars`, `Selections.CreateFull()`, résultats modaux/sismiques, `CalcEngine.Calculate()`. À vérifier dans l'aide Robot / l'explorateur d'objets de la version installée, par un test sur un vrai.rtd. Le code isole chaque appel pour que le test dise vite ce qui casse.
- Alternatives **[FAIT, décision]**: si l'API ne suffit pas, export depuis Robot (CSV / tableau de résultats, IFC, DXF) puis import dans SismoCheck. Le format JSON intermédiaire (Phase 4) rend ce basculement possible sans réécrire le moteur.
**Livrable:** `sismocheck/extracteur_robot.py` (squelette + points [INCERTAIN] marqués).
**Contrôle:** non testable ici (Linux, pas de Robot). Test à faire sur Windows: ouvrir une copie, compter nœuds/barres, fermer. Voir Phase 9.
**Passage:** faisabilité plausible, avec 5 points d'API à confirmer par test. On verrouille la sécurité avant d'écrire plus de code Robot.

## Phase 2 — Sécurité des fichiers et du logiciel (NON NÉGOCIABLE)

**Questions:** 1) Comment garantir que l'original n'est jamais modifié? 2) Et si Robot est déjà ouvert? 3) Et si ça plante en cours? 4) Et si la licence / le fichier pose problème?
**Réponses:**
- **[FAIT, règle implémentée, corrigée le 09/12]** Copie dans `tempfile.TemporaryDirectory`, **sans chmod** (l'ancien chmod modifiait l'original et ne restaurait pas les droits en cas d'exception). Contrôle : SHA-256 + taille + date de modification avant/après (`empreinte()` / `verifier_original()`). Refus de démarrer si Robot est déjà ouvert. PID : processus `robot.exe` avant/après, seuls les nouveaux peuvent être terminés [INCERTAIN : nom `robot.exe` et comportement COM à tester dans le Gestionnaire des tâches]. Timeout réel (`_executer_avec_timeout`, 120 s par défaut). Libération COM : `Marshal.ReleaseComObject`, pas seulement `del app`. Dossier temporaire : `ignore_cleanup_errors=True` si Robot garde un verrou.
- **[FAIT, règle implémentée]** Instance dédiée: `RobotApplication()` neuve. Jamais `GetActiveObject("Robot.Application")` — cette méthode s'attache à une session existante (forum Autodesk) et est interdite ici.
- **[FAIT, règle implémentée]** Aucune sauvegarde (`Project.Close()` sans sauvegarde, `Quit()`), aucun `Calculate()` par défaut (option `--calcul` explicite uniquement).
- Fermeture garantie: `try/finally`, `Quit`, libération COM. Kill du processus en dernier recours, sur NOTRE instance uniquement — **[INCERTAIN]**: le PID Robot n'est pas récupéré par l'API COM standard; à récupérer au lancement (processus enfant) avant de tuer quoi que ce soit. Ne jamais tuer un Robot ouvert par l'utilisateur.
- Erreurs: licence absente → message clair + arrêt; fichier corrompu / version trop récente / timeout → arrêt propre, original vérifié, rapport d'erreur (pas de diagnostic partiel silencieux).
**Livrable:** règles ci-dessus + code dans `extracteur_robot.py` (`main()`: copie → extraction → vérification hash → export JSON, code retour 2 si l'original a bougé).
**Contrôle:** hash testé sur Linux (fonctions `sha256` / copie) — le chemin Robot, lui, reste à tester sous Windows. Voir Phase 9, checklist.
**Passage:** sécurité verrouillée sur le papier. On peut maintenant écrire la grille, en sachant ce qu'on pourra vraiment extraire.

## Phase 3 — Grille RPS

**Questions:** 1) Quelles valeurs de zone / site / importance? 2) Quels critères sont automatisables? 3) Quels seuils sont sûrs? 4) Que faire des seuils non confirmés?
**Réponses:**
- **[FAIT]** RPS 2000 version 2011: décret 2-02-177 (22/02/2002), modifié par décret 2-12-682 du 28/05/2013; décret 2-24-766 du 22/10/2024: reclassement de ~80 communes (Al Haouz, Marrakech, Chichaoua, Taroudant, Ouarzazate, Azilal).
- **[FAIT, sources secondaires concordantes]** Zonage RPS 2011, 5 zones, Amax/g: 0:0,01; 1:0,07; 2:0,10; 3:0,14; 4:0,18. Attention: le RPS 2000 d'origine avait 3 zones (0,01 / 0,08 / 0,16) — ne pas mélanger.
- **[FAIT]** Classes: I=1,30; II=1,20; III=1,00. Sites RPS 2000: S1=1,00; S2=1,20; S3=1,50. **[INCERTAIN]** RPS 2011: 5 types de sites annoncés par une source secondaire — à confirmer dans le texte officiel.
- **[FAIT]** Méthode statique équivalente: hauteur ≤ 60 m, période ≤ 2,00 s, régularité conforme à l'art. 4.3.1. Formule: V = A·S·D·I·W/k. k (portiques ND1/ND2/ND3: 2,00 / 3,50 / 5,00; portiques+refends: 2,00 / 3,00 / 4,00; refends: 1,40 / 2,10 / 2,80).
- **[FAIT]** Régularité en plan: saillies/rentrants, exemple y1+y2 ≤ 0,25×B et x1+x2 ≤ 0,25×L; excentricité: e ≤ 0,20×√(raideur torsion / raideur translation). Régularité en élévation: variation rigidité ≤ 30 %, masse ≤ 15 % entre étages successifs.
- **[INCERTAIN]** Seuil de déplacement inter-étages, formule exacte de D (amplification dynamique), numéros d'articles exacts en version 2011: non confirmés par nos sources. Le moteur ne les invente pas: critère = « non vérifiable » tant que le seuil n'est pas confirmé (texte officiel + encadrante).
**Livrable:** grille implémentée dans `sismocheck/diagnostic.py` (R1–R9), chaque critère avec source + confiance. Séparation: vérifiable automatiquement (R1–R5, R7, R8 si V fourni) / à saisir par l'utilisateur (zone, classe, site, D, W) / hors périmètre (ferraillage, fondations géotechniques).
**Contrôle:** grille relue contre les sources ci-dessus; les 3 valeurs qui divergent entre sources (zonage 3 vs 5 zones, sites) sont marquées et non mélangées.
**Passage:** grille écrite, honnête sur ses incertitudes. On l'architecture pour pouvoir la tester sans Robot.

## Phase 4 — Architecture

**Questions:** 1) Quels modules? 2) Quel langage? 3) Comment tester sans Robot? 4) Comment l'interface parle-t-elle au moteur?
**Réponses:**
- Modules: `extracteur_robot.py` (Windows, COM) → JSON intermédiaire → `diagnostic.py` (pur Python) → `cout.py` → rapport LaTeX (`rapport/rapport_modele.tex`) → `app_tk.py` (Tkinter).
- Langage: Python 3.11+ partout. **[FAIT, justification]** L'API Robot se pilote en Python via pythonnet (forum Autodesk) et le moteur de règles n'a pas besoin de.NET; un seul langage = une seule équipe qui le maintient. C#/.NET est une alternative valable, mais elle doublerait le code pour V1.
- JSON intermédiaire: découplage total. Le moteur et les tests n'ont jamais besoin de Robot. Un.rtd, un export CSV Robot, ou un JSON saisi à la main donnent le même diagnostic.
- Interface: Tkinter (bibliothèque standard, pas de dépendance, Windows/Linux). Parcours: choisir.rtd/.json → compléter zone/classe/site → lancer → voir critères → exporter.
**Livrable:** arborescence `projet/` + ce dossier. Schéma: `[.rtd] → [copie+hash] → [Robot COM invisible] → [modele.json] → [diagnostic.py] → [cout.py] → [rapport.tex / PDF]`, piloté par `app_tk.py`.
**Contrôle:** chaque module importe seul (testé: `diagnostic`, `cout`, `app_tk` sans Robot).
**Passage:** architecture figée. On écrit le prototype extracteur.

## Phase 5 — Prototype extracteur

**Questions:** 1) Que fait-il exactement? 2) Que ne fait-il pas? 3) Comment le lancer? 4) Comment prouver que l'original est intact?
**Réponses:** Voir le code: `extracteur_robot.py`.
- Fait: copie + hash, ouverture invisible de la copie, comptage nœuds/barres, liste des cas, export JSON, fermeture sans sauvegarde, vérification hash, code retour 2 si modification.
- Ne fait pas: ni calcul par défaut, ni sauvegarde, ni attachement à une session existante.
- Lancement (Windows, Robot installé): `pip install pythonnet` puis `python -m sismocheck.extracteur_robot fichier.rtd -o modele.json` (option `--calcul` seulement avec consentement, `--dll` si Interop.RobotOM.dll n'est pas trouvé).
**Livrable:** `sismocheck/extracteur_robot.py` + `requirements.txt`.
**Contrôle:** **non exécutable ici** (Linux, pas de Robot, pas de licence). Les fonctions de copie/hash sont testables et le seront en Phase 9 sur Windows. Les appels Robot sont marqués [INCERTAIN] dans le code, un par un.
**Passage:** extracteur écrit, à tester sur un vrai.rtd. En attendant, le moteur tourne déjà sur JSON.

## Phase 6 — Moteur de diagnostic

**Questions:** 1) Quelles sorties? 2) Comment le score est-il calculé? 3) Que se passe-t-il si des données manquent?
**Réponses:**
- Sorties: liste R1–R9 (conforme / non conforme / non vérifiable, détail, source, confiance), score 0–100 (indicatif: non-conformité = 1, non-vérifiable = 0,4), niveau (faible / modéré / élevé), recommandations.
- Données manquantes → « non vérifiable », jamais « conforme » par défaut. C'est le point le plus important du moteur.
**Livrable:** `sismocheck/diagnostic.py` + `tests/test_diagnostic.py` + `exemples/modele_conforme.json` + `exemples/modele_irregulier.json`.
**Contrôle:** `pytest tests/test_diagnostic.py` → **3 passed**. Cas conforme: 8 conformes, 0 non conforme, 2 non vérifiables (R6 excentricité, R9 drift), score 8. Cas irrégulier: R5, R7, R8 non conformes, score 38, coût > 0. Cas vide: tout « non vérifiable », pas de faux « conforme ».
**Passage:** moteur testé. On chiffre maintenant, avec des prix marqués comme hypothèses.

## Phase 7 — Coût indicatif

**Questions:** 1) Quelles variables? 2) Quels prix? 3) Quelle forme de résultat? 4) Quelles limites?
**Réponses:**
- Variables: surface totale, nombre de poteaux à chemiser, surface de voiles à ajouter, nombre de non-conformités, étude complète (recommandée si nc ≥ 1).
- Prix **[HYPOTHÈSE à valider]** (Maroc, 2026, à confirmer par 2–3 devis): chemisage poteau 800–1 500 DH/ml; voile BA 1 200–2 200 DH/m²; reprise fondations 400–900 DH/m²; étude complète 8 000–25 000 DH; diagnostic SismoCheck 150–300 DH.
- Résultat: fourchette basse/haute par poste + total, jamais un chiffre unique. Exemple testé (cas irrégulier): **111 200 – 238 600 DH**.
- Limites: pas de devis contractuel, pas de prix des matériaux au jour le jour, pas de main-d'œuvre détaillée, pas de coût si aucune non-conformité (0 DH de travaux).
**Livrable:** `sismocheck/cout.py` (+ prix dans `PRIX`, un seul endroit à mettre à jour quand les devis arrivent).
**Contrôle:** testé dans `test_diagnostic.py`: cas conforme → 0 DH; cas irrégulier → bas < haut, > 0.
**Passage:** coût chiffré, honnête. On assemble le rapport et l'interface.

## Phase 8 — Rapport et interface

**Questions:** 1) À quoi ressemble le rapport? 2) À quoi ressemble l'interface? 3) Noir et blanc, vraiment? 4) Que voit l'utilisateur en premier?
**Réponses:**
- Rapport: LaTeX académique, français, noir et blanc, concis — `rapport/rapport_modele.tex` (titre, fichier Robot + SHA-256, zone/classe/site, résultat global, tableau des critères, recommandations, coût en fourchette, limites). Placeholders `<<…>>` à remplir par le moteur. Le PDF de la fiche Diagnostic & Vision (3 pages, FSTG GC3) donne le style à suivre.
- Interface: `sismocheck/app_tk.py` (Tkinter). Écrans: 1) choisir.json/.rtd, 2) saisir zone/classe/site, 3) lancer, 4) voir critères + score + coût, 5) exporter le diagnostic en JSON. Progression affichée dans la zone de texte; pas de barre de progression Robot en V1 (l'extraction est un appel unique).
- Noir et blanc: oui pour le rapport (impression, prof). L'interface, elle, peut garder les couleurs navy/teal de la fiche.
**Livrable:** `rapport/rapport_modele.tex` + `sismocheck/app_tk.py`.
**Contrôle:** `app_tk.py` importé sans erreur (Tkinter présent); le.tex est un modèle à compiler avec XeLaTeX (même chaîne que la fiche, qui a déjà été compilée en PDF 3 pages). Compilation du rapport avec des valeurs réelles: à faire quand le premier vrai diagnostic sortira.
**Passage:** produit assemblé. Reste à le valider sur de vrais fichiers et à le présenter au prof.

## Phase 9 — Validation et packaging

**Questions:** 1) Comment tester sur de vrais.rtd? 2) Quelle checklist de sécurité? 3) Comment installer? 4) Que dire au prof?
**Réponses:**
- Plan de test (quand l'utilisateur fournira les.rtd): 1) un R+3 régulier, 2) un R+4 irrégulier en plan, 3) un fichier sans résultats modaux, 4) un fichier d'une version Robot plus récente, 5) un fichier corrompu. Pour chaque: hash avant/après identique, diagnostic produit, temps < 5 min, aucun Robot resté ouvert.
- Checklist de sécurité: copie faite? original en lecture seule puis restauré? hash identique? instance dédiée? aucune sauvegarde? Robot fermé (processus vérifié)? erreur lisible si licence absente?
- Installation (Windows): Python 3.11+, `pip install pythonnet pytest`, Robot 2022+ + licence, `Interop.RobotOM.dll` trouvé automatiquement (ou `--dll`). Linux: moteur + tests uniquement, pas d'extraction.
- Limites connues: 5 appels Robot [INCERTAIN] à confirmer, seuil de drift [INCERTAIN], sites RPS 2011 [INCERTAIN], prix [HYPOTHÈSE], pas de test sur vrai.rtd ici.
- Feuille de route: S1–2 entretiens (10–15 ingénieurs, guide déjà fait) → S2–3 grille RPS validée par l'encadrante → S2–4 test extracteur sur vrais.rtd → S4 test auprès de la cible, retour positif ≥ 60 %.
- Modèle économique (simple, V1): freemium — 1er diagnostic gratuit, puis 150–300 DH par diagnostic, ou abonnement bureau d'études (à tester en entretien, question 6 du guide). Pas de commission en V1.
**Livrable:** ce dossier + fiche de synthèse ci-dessous.
**Contrôle:** tests moteur 3/3; extracteur et rapport réel: en attente des.rtd.
**Fin:** phases 0–9 terminées, avec les incertitudes écrites noir sur blanc.

---

## Fiche de synthèse pour le prof

**Problème:** petites constructions marocaines R+1 à R+4 non vérifiées RPS 2000/2011, logiciels pro trop coûteux/complexes.
**Solution:** SismoCheck, application locale Windows: elle ouvre une copie d'un.rtd Robot en invisible, extrait la maquette, vérifie la grille RPS, donne un niveau de risque, un coût indicatif et un rapport PDF.
**Valeur:** pré-diagnostic en minutes, rapport exploitable, original jamais modifié (copie + SHA-256), aucune donnée envoyée sur Internet.
**Modèle économique:** freemium puis 150–300 DH par diagnostic / abonnement bureau d'études — à valider par les entretiens.
**Risques:** fiabilité perçue (positionnement « pré-diagnostic indicatif », validation par un ingénieur agréé), API Robot à confirmer par test, seuils RPS à confirmer dans le texte officiel.


## À revoir avec l'encadrante (points ouverts, 09/12)

1. **R1–R3 « conforme » = « renseigné ».** Dès qu'une valeur est saisie, le critère sort « conforme », ce qui revient à « renseigné », pas « conforme ». Laissé tel quel parce que les tests en dépendent. Proposition : un statut « renseigné », exclu du score.
2. **R4 « non conforme » pour un bâtiment > 60 m.** C'est une condition d'applicabilité de la méthode statique équivalente, pas un défaut du bâtiment. Proposition : statut « hors méthode » / « non applicable », pas « non conforme ».
3. **R8 : V Robot > V RPS de plus de 10 % = « non conforme ».** Un effort plus grand est plutôt du côté sûr. La règle exacte du RPS est à confirmer.
4. **Confiance « FAIT » pour des sources secondaires.** Le dossier utilise « FAIT » pour des valeurs qui viennent de sources secondaires (sites, articles), ce qui contredit sa propre convention. Proposition : « FAIT » réservé au texte officiel RPS / à l'aide Robot ; le reste devient « source secondaire » / [HYPOTHÈSE] tant que le texte officiel n'est pas relu.

## Corrections intégrées le 09/12 (fichiers relus par l'utilisateur)

- `extracteur_robot.py`, `app_tk.py`, `cout.py` : versions révisées intégrées telles quelles. `diagnostic.py` : identique à la version déjà corrigée (R5, saillies `None`).
- Sécurité Linux testée ici : `tests/test_securite.py` — empreinte/copie, détection de modification, timeout réel, `pids_robot()` vide hors Windows. **21 tests passent au total** (`pytest tests/` : voir § Corrections du 09/12).
- Pytest lancé ici : **3/3 diagnostic passent**. Cas « conforme » : R5 reste « conforme » — son JSON contenait déjà `saillie_x_m: 2.0` et `saillie_y_m: 1.0`, donc aucun ajout n'était nécessaire. Cas `etude.rtd` partiel : R5 « non vérifiable », 1 conforme / 9 non vérifiables.
- `test_etude_windows.py` mis à jour vers la nouvelle API de l'extracteur (`empreinte`, `suivi`, timeout).
- Robot : rien n'a été exécuté. Aucun test Robot ici (Linux, pas de Robot, pas de licence).


## Corrections du 09/12 (après relecture — version 0.2)

### RPS 2011 : trois erreurs corrigées dans le moteur
1. **Formule de l'effort tranchant.** L'ancienne version écrivait V = A·S·D·I·W/k
   avec A = accélération. La formule RPS 2011 est **F = υ·S·D·I·W/K (éq. 6.1)**,
   où υ est le coefficient de **vitesse** de zone (Tableau 5.1 : 0 / 0,07 / 0,10 /
   0,13 / 0,17). Le moteur calcule désormais V_RPS lui-même quand υ, S, D, I, K,
   W et T sont connus (ex. conforme : D = 2,02, V_RPS = 409 kN).
2. **Sites.** S3 = **1,40** en RPS 2011 (l'ancienne valeur 1,50 venait du RPS 2000).
   S1=1,0 ; S2=1,2 ; S3=1,4 ; S4=1,8 ; S5 = spécialiste (Tableau 5.2).
3. **Facteur D.** Implémenté (Tableau 5.3, §5.2.3.3) en fonction de T et du
   rapport Za/Zv. Déplacements (§8.4) : K·Δel ≤ 0,007·h (classe I),
   ≤ 0,010·h (classes II et III) ; Δg ≤ 0,004·H. Stabilité (§8.2.3) :
   θ = K·W·Δel/(V·h) ≤ 0,10. Période forfaitaire §6.3 (portiques BA :
   0,075·H^(3/4) ; voiles : 0,09·H/√L). Régularité en élévation : rigidité
   **et** masse ≤ 30 % (l'ancienne limite masse ≤ 15 % confondait avec le retrait).
   Sources : texte RPS 2011 reproduit, application de vérification RPS 2011
   (github.com/km1965/MK-Verifications_Sismique-RPS2011), Neogenesis.
   [FAIT - sources secondaires concordantes] — texte officiel à relire.
4. **Points encadrante traités.** R1–R3 = statut **« renseigné »** (pas
   « conforme »), exclu du score. H > 60 m / T > 2 s = **« hors domaine »**
   (pas « non conforme »), exclu du score. R8 : V Robot > V RPS = conforme,
   côté sûr (§6.4.1.b : seul V Robot < 0,90·V RPS est non conforme).

### Extracteur Robot : il lit plus que des comptages
- Coordonnées des nœuds (IRobotNode.X/Y/Z, hors nœuds de calcul) → plan
  (longueur/largeur), hauteur totale, niveaux (cotes Z distinctes), surface
  approximative. Testé sans Robot sur les coordonnées de etude.rtd (6×6 m, 5 m).
- Réactions aux appuis (cas sismique) → effort tranchant à la base ;
  déplacements des nœuds → déplacement global max. Testé avec un mock Robot.
- **Reste non lu :** période modale (noms RobotOM non validés sans Robot —
  à saisir depuis l'analyse modale ; le moteur l'estime par §6.3 sinon),
  saillies (non calculables depuis la boîte englobante), déplacement
  inter-étages par niveau. Ces champs restent None + avertissement.

### Rapport PDF : il existe
- `sismocheck/rapport.py` : remplit `rapport/rapport_modele.tex` (aucun
  `<<...>>` ne survit, testé) et génère le PDF avec fpdf2 (A4, noir et blanc,
  3 pages pour les exemples). Bouton « Exporter le rapport (PDF + .tex) »
  dans l'interface. La compilation XeLaTeX du .tex rempli reste à vérifier
  sur Windows / Overleaf (pas de LaTeX sur ce poste).

### Prix : repères web, toujours hypothèses
- Étude structure villa 150 m² : 10 000–25 000 DH (lechantier.ma, 2026) —
  l'étude complète passe de 8 000 à 10 000 DH en borne basse ; cas irrégulier :
  113 200–238 600 DH. Béton B25 : 708–917 DH/m³ HT ; acier HA : 7,5–8,34 DH/kg
  (CITURBAREA, déc. 2026). Chemisage poteau : aucun repère public trouvé,
  fourchette 800–1 500 DH/ml à valider en priorité par devis.

### Tests : 21 passed
Diagnostic (7) + sécurité (4) + extracteur/mock (6) + rapport (4).
Cas conforme : 9 conformes, 0 non conforme, 1 non vérifiable (R6), score 4.
Cas irrégulier : 4 conformes, 5 non conformes, score 54.
Cas etude.rtd partiel : 2 conformes, 0 non conforme, 11 non vérifiables, score 34.

## Tableau récapitulatif — à valider

| Élément | Statut | Comment vérifier |
|---|---|---|
| RPS 2011: décrets 2-02-177 / 2-12-682 / 2-24-766, 80 communes reclassées | [FAIT] | Texte officiel, Bulletin officiel |
| Zones 2011: 0,01 / 0,07 / 0,10 / 0,14 / 0,18 g | [FAIT] sources secondaires | Texte officiel RPS 2011, catalogue par commune |
| Classes I/II/III: 1,30 / 1,20 / 1,00 | [FAIT] | Texte officiel |
| Sites S1/S2/S3: 1,00 / 1,20 / 1,50 (RPS 2000) | [FAIT] | Texte officiel; 5 types de sites 2011 [INCERTAIN] |
| Hauteur ≤ 60 m, T ≤ 2 s (statique équivalente) | [FAIT] | Texte officiel, art. 4.3.1 |
| V = A·S·D·I·W/k; k portiques 2 / 3,5 / 5 | [FAIT] | Texte officiel; D exact [INCERTAIN] |
| Saillies ≤ 25 %; excentricité 0,20×√(rt/r); rigidité ≤ 30 %, masse ≤ 15 % | [FAIT] | Texte officiel, art. 4.3.2.1 |
| Seuil déplacement inter-étages | [INCERTAIN] | Texte officiel + encadrante |
| Robot COM: RobotApplication, Visible, Interop.RobotOM.dll, pythonnet | [FAIT] | Forum Autodesk / PyPI pyrobotstructural |
| Project.Open, Nodes/Bars, résultats, CalcEngine.Calculate | [INCERTAIN] | Aide Robot + test sur vrai.rtd |
| Prix Maroc (chemisage, voiles, fondations, étude) | [HYPOTHÈSE à valider] | 2–3 devis d'entreprises / bureaux |
| Prix de vente 150–300 DH / diagnostic | [HYPOTHÈSE à valider] | Entretiens, question 6 du guide |
| Moteur de diagnostic (3 tests) | [FAIT] testé | `pytest tests/test_diagnostic.py`: 3 passed |
| Extracteur sur vrai.rtd | [INCERTAIN] | Test Windows, Phase 9 |

## Sources

- RPS 2011, cadre et décrets: https://ahmabtp.com/actualites/rps-2011-construction-parasismique-maroc/
- RPS 2011, zonage et classes: https://francobat.ma/norme-parasismique-antisismique-maroc/
- RPS 2000, méthode statique, régularité: https://fr.scribd.com/document/435615187/sd et https://www.civilmania.com/forums/topic/327-calcul-sismique/
- Robot Python / RobotOM: https://forums.autodesk.com/t5/robot-structural-analysis-forum/python-integration-with-robot/m-p/14360846
- pyrobotstructural: https://pypi.org/project/pyrobotstructural/0.1.0/

## Phase 10 — Migration web v0.3 (09/12, construite et testée sous Linux)

Tkinter remplacé par une application web Flask sur localhost
(http://127.0.0.1:5000), thème clair (bleu nuit #0A2540 + rouge #D5001C du
logo, sarcelle abandonnée). Le moteur n'a pas changé : diagnostic.py,
cout.py, rapport.py, extracteur_robot.py sont intacts (git status vérifié).

### Ce qui a été construit
- `sismocheck/web/app.py` : factory `create_app()`, 5 pages Jinja (accueil,
  import, paramètres, résultats, rapport) + API (`/api/etat`, `/api/import`,
  `/api/exemples/<nom>`, `/api/parametres`, `/api/diagnostiquer`,
  `/api/jobs/<id>`, `/api/nouveau`, `/api/rapport/pdf|tex`,
  `/api/diagnostic.json`). Bind 127.0.0.1:5000, en-têtes nosniff / DENY.
- `sismocheck/web/session.py` : état en mémoire, un seul diagnostic à la fois.
- `sismocheck/web/validation.py` : validation stricte (types/domaines, bool
  rejetés, chaînes numériques rejetées, atomicité tout ou rien).
- `sismocheck/web/serialisation.py` : critères sérialisés tels quels, KPI
  d'affichage (D, V_RPS, V_Robot, T), formatage français.
- `sismocheck/web/extraction.py` : job .rtd en sous-processus (commande exacte
  de app_tk.py, --timeout 120, timeout sous-processus 180 s), thread + job
  UUID + polling 2 s, un seul job à la fois, progression INDICATIVE par étapes
  (Robot n'émet pas d'avancement réel). Normalisation sha256_original -> sha256.
- `lancer.bat` (Windows, double-clic) + `lancer.sh` (Linux/Mac) : venv,
  vérification Flask, refus de seconde instance, nettoyage des dossiers
  temporaires sismocheck_web_* de plus de 24 h, ouverture du navigateur.
- `tests/test_web.py` : 40 tests web (39 du plan + 1 test de pages).

### Vérifié (09/12, Linux, serveur réel + curl)
- `pytest` : **61 passed** (21 existants + 40 web).
- Pages / /import /parametres : 200 ; /resultats et /rapport sans diagnostic : 302.
- Exemple conforme -> score 4/100, D 2,02, V_RPS 409 kN ; irrégulier ->
  54/100, D 1,29, V_RPS 597 kN, coût 113 200–238 600 DH ; etude -> 34/100.
- PDF téléchargé depuis le web : %PDF-, 4 204 octets ; .tex sans placeholder
  restant ; diagnostic JSON complet. Résultats rendus : 5 badges non conformes,
  4 postes de coût, ratio 1,51, paramètres pré-remplis (Za 3, Zv 3, III, S3, T1 0,9).
- Import .rtd sur Linux -> 501 `extraction_non_disponible` ; .rtd sans signature
  OLE -> 400 `fichier_corrompu`. Aucune URL externe dans templates/css/js.
- Tkinter (`app_tk.py`) conservé comme secours en v0.3, marqué déprécié.

### Reste à tester sur Windows (poste de l'utilisateur, Robot installé)
- `lancer.bat` -> navigateur ouvert, accueil clair.
- Import `etude.rtd` : job terminé, 54 nœuds / 12 barres, avertissement
  « période modale : non lue automatiquement », diagnostic lançable.
- Cas « Robot déjà ouvert » -> erreur `robot_deja_ouvert` en moins de 10 s.
- Vérification visuelle des 5 écrans dans un vrai navigateur (captures).

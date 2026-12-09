# Test SismoCheck — fichier etude.rtd

Date : 2026-12-09. Fichier reçu : `workspace/user/files/etude.rtd`.

## 1. Sécurité — original non modifié [FAIT]

- Taille : 2 011 136 octets.
- SHA-256 avant : `ce7897f0e0b5aa307698375e5b956526f9d0c8615c4b9f79a8acb2362f4c0f4b`
- SHA-256 après toutes les lectures : identique.
- Méthode : copie dans `/tmp/etude_copie.rtd`, original mis en lecture seule pendant la lecture, droits restaurés ensuite. Aucune ouverture Robot ici (Linux, pas de Robot) : lecture seule des flux OLE, jamais d'écriture.

## 2. Identification du fichier [FAIT, lu dans le fichier]

- Format : Composite Document File V2 (OLE), Windows.
- Titre : `etude`.
- Version Robot : 33.0.0.6930 (création et modification).
- Modèle (template) : `shell.rtt`, chemin Robot 2020 : `C:\Program Files\Autodesk\Autodesk Robot Structural Analysis Professional 2020\system\template\shell.rtt`.
- Type de structure : `Shell`.
- Résumé Robot : Nœuds : 54 ; Barres, panneaux et objets : 12 ; Éléments finis barres : 35 ; Éléments finis surface : 36 ; Solides : 0 ; Connexions : 0.
- Unités : longueur m, force kN, déplacement cm, masse kg.

## 3. Géométrie extraite des flux OLE (sans Robot) [FAIT, avec réserve]

Flux `RV6STR/NDCOR` : 67 enregistrements de coordonnées (X, Y, Z en m).
- X : 0,0 à 6,0 m. Y : 0,0 à 6,0 m. Z : 0,0 m ou 5,0 m uniquement.
- Plan : 6 m × 6 m. Hauteur : 5,0 m. Un seul niveau (Z = 0 et Z = 5).
- [INCERTAIN] Écart à expliquer : le résumé Robot dit 54 nœuds, le flux NDCOR contient 67 enregistrements. Hypothèse : 54 nœuds de structure + nœuds d'éléments finis. À confirmer dans Robot (liste des nœuds), ne pas trancher ici.

Conclusion géométrie : ce n'est pas un bâtiment R+1 à R+4. C'est un petit modèle coque / test, 6×6 m, 5 m de haut, un seul niveau.

## 4. Sections et matériaux (noms lisibles) [FAIT]

- Poteau BA : `poto 25*25`, poutre BA : `potre 25*30`, poutre `20*20`.
- Dalle 12, coque BA, plancher BA.
- Matériaux : `BETON25`, `Beton fc28`, `ACIER`, `Acier HA 500`.
- Appui : `Encastrement`.

## 5. Cas de charges (noms lisibles) [FAIT, liste à confirmer dans Robot]

- `PERM1`, `PERM2`, `PERM3`, `ELU`, `ELS`, `permanente`, `poids propre`.
- Le mot `Sismique` apparaît dans le fichier, mais seulement comme type de norme dans une liste (`Normale / Extrême / Sismique / Accidentelle`), pas comme un cas de charge nommé du modèle.
- [INCERTAIN] Aucun cas sismique nommé n'a été trouvé dans les flux lisibles. À confirmer dans Robot : liste complète des cas, combinaisons, et résultats modaux/sismiques s'ils existent.

## 6. Résultats — non extractibles sans Robot [INCERTAIN]

- Période fondamentale, effort tranchant à la base, déplacements inter-étages : non trouvés dans les flux OLE lisibles, et non interprétables sans l'API Robot.
- Ne pas inventer ces valeurs. L'extraction Robot (Windows) est nécessaire.

## 7. Diagnostic RPS — impossible sur ce fichier en l'état

Avec le moteur (`sismocheck/diagnostic.py`) et les seules données extraites :
- Hauteur 5 m ≤ 60 m : vérifiable, conforme (seul critère conforme).
- Plan 6×6 m, saillies : non connues → non vérifiable (corrigé : une saillie absente ne vaut plus 0 par défaut).
- Zone, classe, site, ductilité, système de contreventement, période, V, drift, rigidité/masse par niveau : absents → non vérifiables.
- Niveaux : un seul niveau (Z = 0 / 5 m) → hors périmètre V1 (R+1 à R+4).

Donc : **aucun diagnostic RPS ne peut être rendu sur ce fichier**. Le rendre serait inventer des données.

## 8. Ce qu'il faut pour tester vraiment

1. Sur un poste Windows avec Robot 2026 (version 33) + licence : lancer
   `python -m sismocheck.extracteur_robot etude.rtd -o modele_etude.json`
   (le script est dans `projet/sismocheck/extracteur_robot.py`).
2. Me donner, pour ce fichier : zone sismique (commune), classe du bâtiment, type de sol / site, et confirmer s'il y a un cas sismique et une analyse modale dans Robot.
3. Idéalement, un deuxième fichier : un vrai bâtiment R+1 à R+4 en béton armé, avec un cas sismique, pour tester la grille R1–R9.

## 9. Fichiers produits

- `projet/TEST_ETUDE_RTD.md` : ce rapport.
- `projet/exemples/modele_etude_partiel.json` : ce qui a pu être extrait, avec les champs manquants à `null` (pas de valeur inventée).
- `projet/test_etude_windows.py` : script Windows qui lance l'extracteur sur une copie, vérifie le hash, puis lance le diagnostic avec les paramètres que l'utilisateur saisit.

# Documentation visuelle

Charte graphique : instrument de travail sombre — surfaces graphite, hairlines
1 px, une seule couleur d’accent (indigo), police système pour l’interface et
monospace pour les valeurs/logs. Références : Linear, Raycast, Warp, et les
principes de densité de la [developer-tool style gallery](https://style.gallery/library/expression/directions/developer-tool/).

Aucun secret réel n’apparaît dans ces images.

| Image | Contenu |
|---|---|
| [01-interface-principale.png](01-interface-principale.png) | Fenêtre Windows au repos : connexion, coffre Windows, boutons, journal. |
| [02-apres-demarrage.png](02-apres-demarrage.png) | État après « Démarrer » : URL ngrok détectée, journal vert, client connecté. |
| [03-cellule-colab.png](03-cellule-colab.png) | Cellule Colab générée : installation, GitHub, ngrok, serveur puis tunnel, URL affichée. |
| [04-repli-manuel.png](04-repli-manuel.png) | Procédure manuelle avec « Copier la cellule » si le pilotage navigateur échoue. |

Les visuels sont régénérés avec `python3 docs/_capturer_ui.py` (Pillow requis,
déjà installé par `build.bat`). Ce script fait partie de la documentation et
n’est pas embarqué dans l’exécutable Windows.

## Principes appliqués à `client.py`

- **Une seule action primaire** : « Démarrer Colab + client » en indigo ; les
  autres actions sont des boutons secondaires neutres.
- **État toujours visible** : pastille de statut, compteur `x / 4`, vignette
  `OK / INFO / ERREUR` colorée, journal horodaté en bas de fenêtre.
- **Densité** : 4 champs groupés en deux cartes, grille 4 px, pas d’ombre,
  séparations par lignes fines.
- **Clavier** : `Ctrl+Entrée` démarre, `Échap` quitte.
- **Secret** : le mot de passe et les favoris sont masqués (`•`) ; la cellule
  générée ne les affiche jamais, seule l’URL publique est journalisée.

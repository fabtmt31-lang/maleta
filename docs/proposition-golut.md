# Calandreta golut — propositions (maquettes, pas encore développé)

Maquettes dans `docs/maquettes/golut/`, dessinées avec le vrai code du jeu.

| # | Problème | Proposition |
|---|----------|-------------|
| 1 | L'alouette est trop grosse (~30 % de la hauteur) | Taille ×0,65 (~135 px). Elle attrape avec le bec : zone de prise plus étroite (~80 px au lieu de 120). |
| 2 | Objet non voulu parfois impossible à éviter | « S'aparar » sur le bouton 2 : ailes sur la tête ~0,8 s, l'objet rebondit (« PAF ! »), ni point ni pénalité. Recharge ~2 s (jauge sous l'oiseau). |
| 2b | idem | Règle d'équité à l'apparition : jamais d'intrus à moins d'une largeur d'oiseau d'une cible qui tombe en même temps. |
| 3 | Le changement de mot passe inaperçu | Pause ~1,5 s, écran assombri, grande carte centrale « Novèl mot ! » avec dessin, mot, français et n° du tour ; le mot est dit. La carte « vole » vers le bandeau. |
| 4 | idem (non-lecteurs) | Le bandeau garde le dessin du mot et clignote 2 s ; les objets de l'ancien mot partent en fumée ; courte pause d'apparition après le changement. |

À décider : taille de l'oiseau, durée/recharge du bouclier, bouton utilisé, durée de la pause, règle d'équité.

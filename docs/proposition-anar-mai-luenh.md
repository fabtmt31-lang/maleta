# Proposition : « Anar mai luènh » (pour aller plus loin)

*16/12/2026. À valider avant le développement. Maquettes : `maquettes/anar-mai-luenh/`.*

## L'idée

Une nouvelle tuile dans le menu, **« Anar mai luènh — Pour aller plus loin »**.
Elle ouvre une page de ressources pour continuer l'occitan à la maison :
- des médias (Òc Tele, Jornalet…) ;
- des sites et outils en ligne (Dicod'Òc, Vidas…) ;
- de quoi apprendre (Calandreta, cours…) ;
- des jeux, de la musique.

Chaque ressource a une **vignette**, un **titre**, une **description** et un **lien**. Elles sont **classées par thème**.

## Ce que voit le public (maquettes 1 à 6)

1. **Menu** : 8ᵉ tuile, avec une icône boussole et une pastille « Novèl » pendant quelques semaines. La grille passe à 4 colonnes sur ordinateur, comme sur la maquette.
2. **Liste** :
   - un titre, une phrase d'accroche ;
   - des **pastilles de thème** avec le nombre de ressources : Tot · Mèdias · En linha · Aprene · Jòcs · Musica ;
   - des **cartes** : vignette, thème, titre, 2 lignes de description, nom du site.
3. **Filtre** : un clic sur un thème ne montre que celui-ci.
4. **Détail** : au clic sur une carte, une fiche s'ouvre avec la grande vignette, la description complète et le bouton **« Dobrir lo site »**. Le site s'ouvre dans un nouvel onglet : la partie en cours n'est pas perdue.
   - Sur ordinateur, un **QR code** permet d'ouvrir le site sur son téléphone.
5. **Téléphone (portrait)** : liste d'une colonne, vignette à gauche, texte à droite. Les thèmes défilent sur une ligne.
6. **Téléphone (détail)** : grands boutons « Dobrir lo site » et « Tornar a la lista ». Pas de QR code (on est déjà sur le téléphone).

Clavier comme ailleurs : flèches = choisir, Entrée = voir, Échap = retour.

## Ce que voit l'admin sur /gestion (maquettes 7 et 8)

- Nouvelle entrée **« Anar mai luènh »** dans « Contengut ».
- **Liste** :
  - vignette, titre, thème, lien, interrupteur « visible » ;
  - ordre réglé par glisser-déposer ;
  - gestion des thèmes en haut (ajouter, renommer, ordonner).
- **Formulaire** :
  - adresse (https:// seulement), titre, thème, description ;
  - vignette (png/jpg/webp, recadrée en 2:1, aperçu). Sans vignette : couleur du thème et titre écrit dessus.

## Contenu de départ (à confirmer)

Pré-rempli, comme les autres contenus. **C'est vous qui validez les liens et
les textes** : je ne mets pas de logos d'autres organismes sans votre accord.
Les vignettes seront à fournir ou à choisir.

| Thème | Ressource | Lien |
|---|---|---|
| Mèdias | Òc Tele | oc-tele.eu |
| Mèdias | Jornalet | jornalet.com |
| En linha | Dicod'Òc (Lo Congrès) | locongres.org |
| En linha | Vidas | à confirmer |
| Aprene | Calandreta | calandreta.org |
| Jòcs, Musica | à compléter | |

## Détails techniques (pour mémoire)

- Nouvelle table `ressorsas` (thème, titre, description, url, vignette, ordre, visible) et table `ressorsa_temas`.
- Les vignettes vont dans les médias, et sont **sauvegardées et restaurées** comme le reste.
- Les liens sont vérifiés (https:// uniquement) et s'ouvrent avec `rel="noopener"`.
- Le QR code est fabriqué dans le navigateur par une petite bibliothèque incluse (`static/js/qrcode.js`, MIT) : aucune dépendance à installer, aucun service extérieur appelé, marche sans internet sur la borne.
- Le site ne va **pas chercher** lui-même les images des sites cités : la vignette est toujours celle que vous déposez.
- On peut mesurer les clics sur « Dobrir lo site » dans les Estadísticas : quelles ressources intéressent le plus (anonyme, comme le reste).
- Livraison en 0.3.0 par /gestion › Mesa a jorn.

## À décider

1. **Nom** : « Anar mai luènh » vous convient ?
2. **Thèmes de départ** : Mèdias · En linha · Aprene · Jòcs · Musica. Lesquels garder, renommer ou ajouter ?
3. **Description** : en français seulement (comme sur la maquette), ou occitan + français ?
4. **Sur la borne aussi ?** Elle n'a pas internet, mais elle pourrait afficher la même page avec un **QR code** à scanner. Ou bien on la garde réservée au site.
5. **QR code sur ordinateur** : oui / non ?
6. **Compter les clics** dans les statistiques : oui / non ?

## Décisions (réponse du 16/12/2026) et réalisation

1. Nom « Anar mai luènh » : **oui**.
2. Thèmes Mèdias · En linha · Aprene · Jòcs · Musica : **oui** (modifiables dans l'admin : nom oc/fr, icône, couleur, ordre).
3. Descriptions : **occitan et français** (deux champs ; la fiche affiche les deux).
4. **Sur la borne aussi** : tuile dans le menu, fiche avec **QR code seulement** (pas de lien, pas d'internet).
5. **QR code sur ordinateur en plus du lien** « Dobrir lo site » ; sur téléphone, le lien seul (le QR est masqué).
6. **Clics comptés** : chaque fiche ouverte (« vues ») et chaque lien ouvert (« clics ») ; visibles dans Admin › Anar mai luènh (remise à zéro possible) et dans les Estadísticas (sessions « Anar mai luènh »).

Livré sur la borne (à la fusion avec la branche principale) et site **0.3.0**. Les ressources de départ (Òc Tele, Jornalet, Dicod'Òc, Calandreta) et leurs textes occitans sont **à relire** ; Vidas n'est pas ajouté (adresse à confirmer) ; pas de vignettes fournies.

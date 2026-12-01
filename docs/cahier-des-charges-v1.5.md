# v1.5 — diaporama, jeux, interface, manette : proposition (avant développement)

Statut : **réalisé en v1.5** (choix de Fabien au §8). Maquettes dans
[`docs/maquettes/v1.5/`](maquettes/v1.5/) (données et photos fictives).

## 1. Le diaporama en écran de veille

**Aujourd'hui :** le diaporama ne se lance qu'à la main, par l'icône « Cadre
fotó » du menu. Le menu, écran d'accueil, ne passe jamais en veille tout seul.

**Proposé** (maquette `4-admin-diaporama.png`, volet « Velha ») :

- **Écran de veille automatique** (on / off) après un **temps d'inactivité**
  réglable : 30 s, 1 min, 2 min, 5 min ou 10 min.
- Il ne se déclenche que depuis le **menu** et les **écrans de fin de partie**,
  **jamais pendant une partie**. Un objet posé (Descoberta) revient d'abord au
  menu (délai actuel), puis passe en veille.
- Option **« seulement à certaines heures »**, par exemple pendant la pause de
  midi et après la classe. Sinon, toute la journée.
- Sortie de veille : comme aujourd'hui, n'importe quel bouton, une touche ou
  un objet posé.

## 2. Un bandeau « Vèni jogar ! » sur le diaporama

Objectif : qu'on comprenne que la borne est **plus qu'un cadre photo
numérique** (maquettes `1-veille-mosaique.png`, `2-veille-affiche.png`, volet
« Bandeau »).

- Activable ou non.
- **Texte occitan + texte français** modifiables.
- Par défaut : « Vèni jogar amb la Maleta ! » / « Viens jouer : appuie sur un
  bouton ou pose un objet sur la valise. »
- Icône de manette et rappel du bouton à appuyer (le vrai bouton réglé).
- Affichage : **toujours visible**, ou **apparaît régulièrement** (toutes les
  20 s, avec une légère animation). Position en bas ou en haut.
- Sur une **affiche**, le bandeau devient un encart réduit dans un coin, pour
  ne pas cacher l'annonce.

## 3. Un diaporama plus vivant

Proposé (maquette `1-veille-mosaique.png`, volet « Animation ») :

- **Transitions** à cocher, tirées au hasard parmi celles cochées :
  - fondu ;
  - glissement ;
  - **zoom lent** (effet « Ken Burns ») ;
  - **mosaïque de 2 ou 4 photos** qui se remplacent une à une en fondu ;
  - polaroïds (photos posées en biais), en option.
- **Ordre** : au hasard, ou dans l'ordre de la liste.
- **Durée** par défaut d'une photo (4, 6, 8 ou 12 s). Elle reste modifiable
  photo par photo, comme aujourd'hui.
- **Photos « plein écran (affiche) »**, avec une case dans *Fotos & vidèos*
  (maquette `2-veille-affiche.png`) :
  - affichées **seules, entières, sans recadrage ni effet**, jamais en
    mosaïque ;
  - plus longtemps (15 s par défaut) ;
  - pour les annonces : fête de l'école, réunion...
- Les **vidéos** restent seules à l'écran, jusqu'au bout.
- Tout se fait dans le navigateur de la borne, en CSS, sans bibliothèque ni
  Internet. Les effets restent légers pour le petit PC.

## 4. Réglage de la manette : un volet par jeu

Maquette `6-admin-manette-accordeon.png`. La page actuelle est une longue
liste. Proposé :

- Une page **Configuracion > Manèta & clavièr** séparée, en **volets
  dépliables** (« accordéon »), un par jeu :
  - Général ;
  - Tròba l'objècte ;
  - Ven de l'occitan ? ;
  - Quiz Calandreta ;
  - Duèl Occitan ;
  - Memòria & Vilatges ;
  - Centre de jòcs (lien vers son propre réglage).
- Sur chaque volet : **« ✓ réglé »** ou **« ⚠ n action(s) sans bouton »**,
  pour voir d'un coup d'œil ce qui manque.
- **Chaque jeu a ses propres boutons**, sans partage entre jeux :
  - **Quiz** : réponse A, B, C et abandonner. Aujourd'hui, ses réponses A et B
    sont **partagées** avec « Ven de l'occitan ? ».
  - **Ven de l'occitan ?** : « Vertadièr », « Fals », abandonner.
  - **Duèl** : joueur 1 A/B, joueur 2 A/B, abandonner.
  - **Tròba l'objècte** : abandonner, plus un nouveau bouton facultatif
    **« passer cet objet »**. Aujourd'hui, Tròba n'a aucun bouton à lui.
  - **Memòria** : retourner une carte, abandonner (les déplacements restent
    ceux du Général).
- **Mise à jour sans rien perdre** : les réglages actuels sont recopiés dans
  les nouveaux boutons. Par exemple, la réponse 1 actuelle devient « Quiz
  réponse A » **et** « Vertadièr ». Ensuite, chacun se change séparément.
- Inchangé : « Tester la manette », valeurs par défaut, texte affiché sur la
  borne, plusieurs actions possibles sur un même bouton.

## 5. Activer ou non certains jeux, et régler l'interface

Maquettes `5-admin-jocs-interface.png` et `3-menu-4-jeux-navigation.png` :
nouvelle page **Configuracion > Jòcs e interfàcia**.

- **Jeux du menu** : interrupteur par jeu (un jeu masqué disparaît du menu,
  son contenu est gardé) et **ordre** (glisser, ou ↑ ↓).
- **Menu** :
  - disposition des tuiles : automatique, 2, 3 ou 4 colonnes ;
  - bandeau « Pose un objet » oui / non ;
  - icône « Cadre fotó » oui / non ;
  - icône Admin oui / non ;
  - numéros 01, 02… oui / non.
- **Délai de retour au menu** après inactivité (objet posé, Memòria) : 20 s,
  40 s, 1 min ou 2 min. Aujourd'hui, ce délai ne se change que par une variable
  système.
- **Aperçu** du menu dans la page.
- Les statistiques et le dashboard ignorent les jeux masqués. Leurs anciennes
  parties restent comptées.

## 6. Pourquoi haut / bas ne déplacent pas verticalement dans le menu

**Cause trouvée** (code, pas un défaut de manette) :

- Dans le menu, haut et bas font **exactement la même chose que gauche et
  droite** : tuile précédente / suivante.
- C'est un choix de la v0.9 : le serveur ne connaissait pas le nombre de
  colonnes, puisque la grille s'adapte à l'écran, et faisait donc défiler les
  tuiles une par une.
- Avec 3 colonnes, « bas » sur Tròba va donc sur « Ven de l'occitan ? »
  (à droite) au lieu de « Memòria » (en dessous).

**Proposé** (maquette `3-menu-4-jeux-navigation.png`) :

- L'écran de la borne indique au serveur combien de colonnes il affiche
  vraiment (et le redit si la disposition change).
- **Bas / haut** : tuile du dessous / du dessus.
- **Haut depuis la première rangée** : les icônes du haut (Cadre fotó, Admin).
- **Bas depuis les icônes** : retour à la première rangée.
- Gauche / droite : inchangés.
- Le choix « 2, 3 ou 4 colonnes » (§5) donne une grille fixe ; en
  « Automatique », la borne mesure.

## 7. Questions à trancher avant le développement

1. **Veille automatique** : activée par défaut après **2 min** ?
2. **Bandeau** :
   - textes par défaut ci-dessus OK ?
   - toujours visible, ou apparaît toutes les 20 s ?
3. **Transitions** : lesquelles cochées par défaut ?
   - proposé : fondu, zoom lent, mosaïque 2 et 4 ;
   - pas les polaroïds.
4. **Tròba l'objècte** : ajouter le bouton « passer cet objet » ? Aujourd'hui,
   il faut trouver l'objet pour avancer.
5. **Abandonner** : un bouton par jeu, valant par défaut le « Retour au menu »
   actuel, ou garder un seul « Retour au menu » général ?
6. **Organisation de Configuracion** : trois pages séparées ?
   - Diaporama ;
   - Jòcs e interfàcia ;
   - Manèta & clavièr.

   La page actuelle garde le PIN, le modèle d'interface, la bannière et les
   textes.

## 8. Choix de Fabien et réalisation (v1.5)

1. **Veille automatique** : activée par défaut après **10 min**.
2. **Bandeau** : textes proposés, **toujours visible**.
3. **Transitions par défaut** : fondu, zoom lent, mosaïques 2 et 4 (polaroïds
   disponibles, non cochés).
4. **Tròba** : bouton « passer cet objet » ajouté (`troba_skip`, affiché
   « Passat ! », l'objet est révélé puis on passe au suivant).
5. **Abandonner** : « Retour au menu » **commun** à tous les jeux (pas de
   bouton par jeu).
6. **Configuracion** : trois pages, `config_maneta`, `config_jocs` et
   `config_diaporama`.

Notes de réalisation :

- **Actions** :
  - `vertadier_yes` / `vertadier_no`, `quiz_a` / `quiz_b` / `quiz_c` et
    `troba_skip` remplacent `answer_1` / `answer_2` / `answer_3` ;
  - les anciens réglages sont convertis à la lecture
    (`settings_manager.LEGACY_ACTIONS`), textes affichés compris.
- **Menu** :
  - `game_controller.reload_settings()` après chaque enregistrement ;
  - colonnes mesurées par l'écran (évènement socket `menu_layout`) ;
  - déplacement vertical : `_move_menu_row`.
- **Veille** :
  - minuteur réarmé à chaque changement d'écran du menu
    (`_arm_veille_timer`) ;
  - l'inactivité qui l'a déclenchée n'est pas comptée dans les
    statistiques.
- **Diaporama** : `static/js/kiosk.js` (`nextDiaporamaSlide`), CSS dans
  `kiosk-base.css`, sans bibliothèque.
- **Vérifié dans Chromium** :
  - navigation verticale ;
  - fondu, zoom lent, mosaïques 2 et 4, polaroïds ;
  - affiche avec bandeau réduit ;
  - sortie de veille au clavier ;
  - nouvelles pages admin, sans débordement.

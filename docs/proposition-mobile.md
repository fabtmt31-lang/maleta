# Proposition : La Maleta en linha sur téléphone

*16/12/2026 — à valider avant de commencer.*

## Constat (essais sur Pixel 7 et iPhone 13, version 0.1.3 — captures dans `maquettes/mobile/`)

- **Paysage** : le jeu tient, mais dans un cadre 16:9 entouré de bandes noires,
  et le pied de page (« Qu'es aquò ? », mentions…) prend ~15 % de la hauteur.
  Sur un écran de 360 px de haut, les petits textes (sous-titres des tuiles,
  aides) tombent à 5–6 px : illisibles.
- **Aides clavier partout** (« Entrée validar », « Échap abandonar », bandeau
  « Juga amb lo clavièr ») : sans objet sur un téléphone, et il n'y a **aucun
  bouton retour visible** — on ne peut quitter un jeu qu'au clic droit ou à Échap.
- **Portrait** : la fenêtre « Començar » est coupée, puis le message « Vira lo
  telefòn ».
- **Pas de plein écran** : les barres du navigateur mangent encore de la hauteur.
- Ce qui marche déjà au doigt : tuiles, réponses, cartes, pictos, Escota,
  Golut (glisser pour bouger, toucher en haut pour sauter).

## Ce que je propose

Pas de deuxième site : **le même site s'adapte** quand il détecte un écran
tactile (`pointer: coarse`) ou petit. Ordinateur et borne inchangés.

### 1. Plein écran automatique
- Au toucher de **« Començar »** (un geste est obligatoire pour les navigateurs) :
  passage en plein écran et verrouillage en paysage (Android).
- **iPhone** : Safari ne permet pas le plein écran d'une page. La solution est
  **« Ajouter à l'écran d'accueil »** : le site devient une icône qui s'ouvre
  sans barres, comme une appli (manifeste web, icônes, écran de démarrage
  jaune). Une petite bulle l'explique la première fois sur iPhone.
- Même chose sur Android (Chrome propose « Installer l'appli »).

### 2. Tout l'écran pour le jeu
- En paysage sur téléphone : plus de cadre 16:9 ni de bandes noires, le jeu
  occupe tout l'écran (encoche et barre du bas respectées).
- Le pied de page disparaît pendant le jeu ; ses liens passent dans un petit
  bouton « i » du menu.

### 3. Une mise en page « compacte » (écrans de moins de ~500 px de haut)
- Menu : titre « Tria un jòc » plus petit, tuiles plus basses, sous-titres
  lisibles (12 px minimum), icônes son / plein écran / recòrds en haut.
- Jeux : en-têtes resserrés ; zones de réponse d'au moins 44 px de haut
  (taille conseillée pour un doigt).
- Memòria : grille de cartes plus grande, le panneau de gauche réduit à une
  ligne (parelhs, temps).

### 4. Commandes tactiles au lieu des aides clavier
- Aides clavier et bandeau masqués sur écran tactile.
- **Bouton « ← » visible en haut à gauche** de chaque jeu (abandonner /
  revenir), à la place de « Échap ».
- Golut : glisser = bouger, **toucher n'importe où = sauter**.
- Initiales d'un recòrd : toucher une case ouvre **le clavier du téléphone**
  (plus simple que ▲ ▼), boutons « Validar » / « Passar » gardés.
- Escota : barre de lecture et boutons pause / −10 s / +10 s touchables.
- Petite vibration à la bonne / mauvaise réponse (Android ; facultatif).

### 5. Portrait : deux choix possibles
- **A (conseillé pour commencer)** : on garde « Vira lo telefòn », mais propre :
  la fenêtre « Començar » ne doit plus être coupée, et le plein écran + paysage
  se font au même toucher. Peu de travail, fiable.
- **B (plus tard)** : de vraies mises en page portrait pour les jeux qui s'y
  prêtent (menu en liste, Ven de l'occitan, Quiz, Qué ausisses, recòrds,
  Escota). Memòria, Golut et Ont es ? resteraient en paysage. Environ deux fois
  plus de travail, et chaque jeu à revérifier.

### 6. Tablettes
- Comme l'ordinateur (16:9 tient bien), avec les commandes tactiles du §4.

## Comment je travaillerais
1. Maquettes de 5 écrans sur téléphone (accueil, menu, Quiz, Memòria,
   initiales) pour validation, comme pour la version web.
2. Réalisation dans les fichiers du site seulement (`web/`) : la borne n'est
   pas touchée.
3. Essais automatiques sur téléphones simulés (Android, iPhone, tablette),
   puis **essai sur vos vrais téléphones** (le plein écran et l'installation
   sur l'écran d'accueil ne se vérifient vraiment que sur un appareil).
4. Livraison en 0.2.0 par /gestion › Mesa a jorn.

## À décider
1. Portrait : **A** (rester en paysage) ou **B** (portrait pour une partie des jeux) ?
2. Proposer « Ajouter à l'écran d'accueil » (l'appli sans barres) : oui / non ?
3. Vibrations : oui / non ?
4. Maquettes d'abord, ou directement la réalisation ?

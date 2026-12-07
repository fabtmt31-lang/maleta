# v1.8 — scores, jeux regroupés, étiquettes, Polet golut : proposition

Statut : **proposition, pas de développement** (en attente des choix de
Fabien). Maquettes dans [`docs/maquettes/v1.8/`](maquettes/v1.8/) (données
fictives).

Le menu passe de 6 jeux à 5, plus l'arcade épinglée (maquette
`1-menu-regroupe.png`) :

- Tròba l'objècte ;
- Ven de l'occitan ;
- **Memòria** (objets, vilatges, thèmes) ;
- **Quiz** (1 ou 2 joueurs) ;
- **Polet golut** (nouveau) ;
- les **jeux d'arcade épinglés**.

Une icône 🏆 « Recòrds » apparaît à côté du diaporama.

## 1. Recòrds : scores du jour et de toujours

Maquettes `6-record-initiales.png`, `7-records.png` et `11-records-admin.png`.

- Les recòrds s'activent **jeu par jeu**, dans la rubrique du jeu (§2).
- **Fin de partie** : si le score entre dans le top 10 du jour, la borne
  demande les **initiales**, en 3 lettres façon arcade.
  - ▲▼ change la lettre, ◀ ▶ change de case, 1 valide, 2 passe.
  - Si on passe, le joueur est inscrit « ??? ».
- **Tableaux** « Uèi » (aujourd'hui, remis à zéro à minuit) et « De
  totjorn » (depuis toujours), un onglet par jeu.
  - On les ouvre par l'icône 🏆 du menu.
  - Ils s'affichent aussi en fin de partie.
  - En option, ils peuvent passer dans le diaporama : ça donne envie de
    jouer.
- **Ce qui compte pour chaque jeu** :

  | Jeu | Score |
  |---|---|
  | Tròba | bonnes réponses, plus un bonus de rapidité pour départager |
  | Ven de l'occitan | bonnes réponses, plus un bonus de rapidité |
  | Quiz 1 joueur | bonnes réponses, plus un bonus de rapidité |
  | Memòria | score pondéré (§8) |
  | Polet golut | points |
  | Quiz 2 joueurs | à décider (question 1) |

- **Admin** :
  - liste des recòrds par jeu, avec « Retirer » (pour des initiales
    malvenues) ;
  - remise à zéro du jour ou de tout.
- Les recòrds **ne partent pas dans l'export** du contenu, comme les
  statistiques.
- Ils sont gardés **2 ans**, comme les statistiques.

## 2. Configuracion > Jòcs : une rubrique par jeu

Maquette `10-configuracion-jocs.png`.

- En haut, **une carte par jeu** : interrupteur marche / arrêt, résumé du
  contenu, lien « Régler ».
- Chaque jeu a ses **onglets** :
  - **Réglages** :
    - temps par question ;
    - nombre de questions par manche ;
    - étiquettes utilisées ;
    - bonus de rapidité ;
    - bouton « passer » ;
  - **Contenu** : lien vers la liste filtrée (objets avec tag, mots,
    questions, vilatges, thèmes) ;
  - **Boutons** : le volet du jeu dans Manèta & clavièr ;
  - **Recòrds** : la liste des scores du jeu.
- Les réglages communs restent en tête de la page : ordre des tuiles,
  colonnes, retour au menu.
- Les futurs réglages d'un jeu iront dans sa rubrique.

Réglages proposés pour chaque jeu :

| Jeu | Réglages |
|---|---|
| Tròba | temps par objet (10 à 60 s ou sans limite), objets par manche, étiquettes, bouton « passer » |
| Ven de l'occitan | temps par mot, mots par manche |
| Memòria | thèmes proposés, tailles de partie (6 / 12 paires), score avec ou sans temps |
| Quiz | temps par question, questions par manche, mode 1 et / ou 2 joueurs |
| Polet golut | durée de la partie, durée d'un tour, vitesse, étiquettes |
| Arcada | jeux épinglés, durée maximale d'une partie |

## 3. Une seule Memòria, avec des thèmes

Maquettes `2-memoria-themes.png` et `8-etiquetas.png`.

- Une seule tuile **Memòria**, qui remplace « Memòria » et « Memòria
  vilatge ».
- Au lancement, on choisit d'abord le **thème** :
  - « Totes los objèctes » ;
  - « Vilas e vilatges » (l'ancienne Memòria vilatge) ;
  - un thème par **étiquette** marquée « thème Memòria » (Nadal, Natura,
    Cosina…).
- On choisit ensuite la **taille** de la partie, comme aujourd'hui.
- Une étiquette ne devient un thème que si elle a **au moins 6 objets avec
  image**, sinon on ne pourrait pas faire la grille.

## 4. Une vraie gestion des étiquettes

Maquettes `8-etiquetas.png` et `9-objet-etiquettes.png`.

- **Nouvelle page « Etiquetas »**, sous Objèctes & tags. C'est la liste
  officielle, avec pour chaque étiquette :
  - le nom occitan ;
  - le nom français ;
  - une couleur ;
  - le nombre d'objets ;
  - l'interrupteur « thème Memòria ».
- Actions sur une étiquette :
  - **Renommer** : tous les objets sont mis à jour ;
  - **Fusionner** : réunit deux étiquettes en une ;
  - **Supprimer**.
- **Anti-doublon** : à la création, les accents et majuscules sont ignorés
  et les noms proches sont signalés. Exemple : « noel » proposera
  « Nadal (Noël) ».
- **Dans un objet** :
  - on choisit **une ou plusieurs étiquettes** dans la liste, avec une
    recherche ;
  - on ne peut plus rien taper librement ;
  - « + créer l'étiquette » passe par la même vérification.
- **Liste des objets** :
  - filtre par étiquette ;
  - action groupée « Ajouter / retirer une étiquette ».
- **Ancien champ « catégorie »** : il est **oublié** (choix de Fabien), et
  les objets repartent sans étiquette.
- L'export et l'import du contenu prennent les étiquettes. Un import ancien
  ignore les catégories, sans erreur.

## 5. Un seul Quiz, 1 ou 2 joueurs

Maquette `3-quiz-joueurs.png`.

- Une tuile **Quiz**. Au lancement, on choisit **« 1 jogador »** ou **« 2
  jogadors »**.
- Ce sont les mêmes questions dans les deux cas, ce qui est déjà le cas
  depuis la v1.41.
- 1 joueur, c'est le quiz actuel : 3 réponses.
- 2 joueurs, c'est le Duèl actuel : 2 réponses, et les boutons de chaque
  joueur restent séparés.
- Dans l'admin, Manèta & clavièr garde les volets « Quiz » et « Duèl »
  séparés : ce sont des boutons différents.

## 6. Épingler des jeux d'arcade au menu

Maquettes `12-arcade-epingle.png` et `1-menu-regroupe.png`.

- Dans la bibliothèque des jeux, un interrupteur **« Épinglé au menu »** sur
  chaque jeu. Aprene peut aussi être épinglé.
- Un jeu épinglé a sa **tuile** dans le menu, avec sa jaquette.
- **Option** : regrouper tous les jeux épinglés dans une seule tuile
  « Arcada », qui ouvre leur liste.
- **Durée maximale** d'une partie, à régler (5 / 10 / 20 min ou sans
  limite) :
  - un message « dernière minute » prévient ;
  - puis la borne revient au menu.
- Pour quitter : la combinaison déjà réglée (Start + Select).
- Les jeux non épinglés restent cachés, comme aujourd'hui.

## 7. Nouveau jeu : Polet golut

Maquette `4-polet-golut.png`.

Nom proposé : « Polet golut », le poussin gourmand. Fabien vérifie
l'occitan.

- **But** : un **mot occitan** s'affiche, par exemple « POMA », et on
  l'entend si l'objet a un son. On déplace le poussin pour **attraper tout
  ce qui correspond** et **éviter le reste**.
- **Ce qui tombe** : les **images des objets** de la maleta. Il n'y a rien à
  créer : il suffit d'objets avec image, et on peut se limiter à certaines
  étiquettes.
- **Partie** :
  - **1 minute** ;
  - un **nouveau mot à chaque tour**, toutes les 8 secondes environ ;
  - ça accélère à chaque tour.
- **Points** :
  - +10 pour un bon objet attrapé ;
  - −5 pour un mauvais ;
  - +5 de bonus si on attrape tous les bons objets d'un tour.
- **Commandes** : ◀ ▶ pour bouger. Un saut sur le bouton 1, à garder ou
  non.
- **Fin** : « Cric e crac, es acabat ! », le score, puis les recòrds.
- **Technique** : le jeu se dessine dans la page de la borne (canvas). Il
  n'a besoin de rien d'autre : ni réseau, ni nouveau matériel.

## 8. Memòria : temps, essais et score total

Maquette `5-memoria-fin-score.png`.

- La fin de partie affiche le **temps**, les **essais** et le **score
  total**. Le score total pèse les deux.
- **Formule proposée** :
  - 1000 − 25 par essai en trop − 4 par seconde ;
  - jamais sous 0 ;
  - × 2 pour une grande partie (12 paires).
- Exemple : 6 paires en 14 essais et 72 s :
  1000 − 25 × 8 − 4 × 72 = **512**.
- Le chrono démarre à la première carte retournée.
- Le recòrd est classé **par taille de partie**. Le thème n'est qu'une
  information affichée.

## 9. Questions à trancher

1. **Recòrds du Duèl** (Quiz 2 joueurs) : enregistrer le score du gagnant,
   les deux scores, ou rien ?
2. **Initiales** : 3 lettres arcade, ou plutôt un prénom court
   (8 lettres) ?
3. **Recòrds dans le diaporama** : oui ou non ?
4. **Thèmes Memòria** : seulement les étiquettes cochées « thème », ou
   toutes celles qui ont assez d'objets ?
5. **Arcade** : une tuile par jeu épinglé, ou une seule tuile « Arcada » ?
   Et quelle durée maximale par défaut ?
6. **Polet golut** : le nom vous va-t-il ? Faut-il le saut ? Et une partie
   de 1 min avec des tours de 8 s ?
7. **Score Memòria** : la formule (25 points par essai en trop, 4 par
   seconde) vous va-t-elle, ou faut-il donner plus de poids au temps ou aux
   essais ?
8. **Ordre de développement** : je propose de livrer en trois versions.

   | Version | Contenu |
   |---|---|
   | v1.8 | étiquettes, rubriques des jeux, Memòria à thèmes et score, Quiz regroupé |
   | v1.81 | recòrds, épinglage arcade |
   | v1.9 | Polet golut |

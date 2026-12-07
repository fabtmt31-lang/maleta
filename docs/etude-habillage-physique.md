# Habillage physique : la Maleta en vraie valise — étude

Statut : **étude, rien n'est fabriqué ni développé**. Maquettes dans
[`docs/maquettes/habillage/`](maquettes/habillage/). Les cotes, les poids
et les prix sont des **ordres de grandeur** : ils sont à vérifier sur le
matériel réellement choisi.

## 1. Le principe

Une grosse valise qui s'ouvre comme un ordinateur portable :

- **le couvercle** porte l'écran ;
- **le fond** sert de plateau de jeu :
  - les commandes arcade des deux joueurs ;
  - la zone où l'on pose les cartes (lecteur NFC caché dessous) ;
  - un bac pour ranger les cartes ;
- **sous le plateau**, on cache le mini-PC, les alimentations, le son et
  l'électronique des boutons.

Sur le stand, il n'y a qu'**un câble à brancher** (la prise secteur) et
**un interrupteur**. Valise fermée, tout est protégé pour le transport.

Maquette `1-coupe.png` : la valise ouverte, vue de côté.

## 2. La taille : c'est le plateau à 2 joueurs qui la fixe

Le Duèl Occitan et les jeux du centre de jòcs se jouent à deux. Un poste
de joueur (un manche + 6 boutons) demande environ **21 cm de large** pour
qu'on ne se cogne pas les mains. Avec la zone « carte » au centre
(≈ 14 cm), le plateau fait donc **au moins 56 à 58 cm de large**.

Un couvercle de cette largeur accueille naturellement un écran de **24″**
(dalle ≈ 54 × 32 cm). Prendre plus petit ne fait pas gagner de place.

| | Compacte (écran 15,6″) | **Référence (écran 24″)** |
|---|---|---|
| Valise fermée | ≈ 45 × 35 × 15 cm | **≈ 62 × 46 × 23 cm** |
| Poids estimé | ≈ 6–8 kg | **≈ 11–13 kg** |
| Joueurs | 1 seul poste confortable, Duèl serré | **2 postes complets** |
| Écran | moniteur portable USB-C | moniteur de bureau sans son pied |
| Vu de loin sur un stand | peu | **oui, attire du monde** |

Proposition : **la version de référence, écran 24″** (ou 21,5″ si le
poids devient gênant : le plateau garde la même taille).

## 3. La valise elle-même

Trois pistes :

1. **Caisse en contreplaqué** (peuplier 9–12 mm) avec la quincaillerie
   des « flight cases » : coins, poignée, fermetures papillon, profilés
   d'angle. **Recommandée** :
   - le bois ne gêne pas le lecteur NFC ;
   - facile à percer, à visser, à réparer ;
   - on fait les dimensions exactes de l'écran choisi.
2. **Valise aluminium du commerce** (valise à outils / flight case
   ≈ 60 × 45 × 20 cm). Plus simple à acheter, mais :
   - le métal bloque le NFC : il faut **un plateau en bois** au-dessus du
     lecteur, sans aluminium à moins de 3 cm ;
   - une coque métallique doit être **reliée à la terre** (230 V à
     l'intérieur) ;
   - les cotes intérieures imposent l'écran.
3. **Valise plastique rigide étanche.** Très solide mais chère dans cette
   taille, et difficile à découper proprement pour les prises.

Dans tous les cas :

- **charnière solide** sur toute la longueur + **compas d'abattant** (ou
  charnière à frein) qui tient le couvercle à ≈ 105° ;
- **pieds caoutchouc** sous le fond, pour ne pas glisser sur la table ;
- **fermetures à clé** si la valise reste seule la nuit sur un salon.

## 4. Le plateau et les commandes

Maquette `2-plateau.png`.

### 4.1 Disposition

- **Joueur 1 à gauche, joueur 2 à droite** : un manche 8 directions et
  6 boutons Ø 30 mm chacun (2 rangées de 3, la disposition arcade
  classique).
- **Au centre** :
  - la zone **« Pausa la carta aquí »**, à la taille d'une carte bancaire
    avec de la marge ;
  - au-dessus : **Start J1**, **Menu**, **Start J2** ;
  - en dessous : **Passar**, pour sauter un objet dans Tròba l'objècte.
- **Côté charnière** : les deux grilles de haut-parleurs et le **bac à
  cartes** encastré.
- Le plateau : contreplaqué 6 mm recouvert d'un **vinyle imprimé** (croix
  occitane, couleurs du modèle d'interface, nom de la Maleta), avec une
  **plaque de plexi 2–3 mm** par-dessus pour résister aux mains d'enfants.

### 4.2 Une couleur = un rôle, dans tous les jeux

Les boutons sont déjà réglables jeu par jeu dans *Configuracion >
Manette*. Il suffit de toujours suivre la même logique de couleurs :

| Bouton | Ven de l'occitan ? | Quiz | Duèl | Menu, Memòria | Consoles |
|---|---|---|---|---|---|
| Manche | — | — | — | se déplacer | croix |
| 1 vert | Vertadièr | A | réponse 1 | Valider | bouton |
| 2 rouge | Fals | B | réponse 2 | — | bouton |
| 3 jaune | — | C | — | — | bouton |
| 4 · 5 · 6 | — | — | — | — | boutons en plus (SNES) |
| Menu | retour | retour | retour | retour au menu | — |
| Start J1 / J2 | — | — | — | Valider | Start |
| Passar | — | — | — | Tròba : passer | — |

Pour le Duèl, le joueur 1 utilise ses boutons 1 et 2, le joueur 2 les
siens. Pour sortir d'un jeu de console : Select + Start, comme aujourd'hui
(Start + Menu sur le plateau).

### 4.3 L'électronique des boutons : un point à trancher

Les boutons sont reliés à une petite **carte encodeur** USB, que le PC voit
comme une manette ou comme un clavier. Il faut choisir en sachant une
chose sur le logiciel actuel :

> Le kiosque (menu et jeux occitans) reconnaît **un numéro de bouton**,
> sans savoir **de quelle manette** il vient. Si les deux joueurs ont
> chacun leur carte « manette », le bouton 1 du joueur 1 et le bouton 1 du
> joueur 2 font la même chose : le Duèl ne peut plus savoir qui a répondu.
> Le centre de jòcs (émulateur), lui, distingue déjà les deux manettes.

| Option | Matériel | Ce qu'il faut côté logiciel |
|---|---|---|
| **A. Deux cartes « manette »** (type *Zero Delay*, livrées avec la plupart des kits arcade 2 joueurs) | le plus courant, le moins cher | **petit développement** : reconnaître la manette du joueur 1 et celle du joueur 2 dans *Configuracion > Manette* |
| B. Une carte « 2 joueurs » vue comme **une seule** manette | plus rare, à vérifier sous Debian avant achat | rien : chaque bouton a son propre numéro |
| C. Une carte **« clavier »** (chaque bouton = une touche) | un peu plus cher | rien : le clavier est déjà réglable dans le kiosque et dans l'émulateur |

Proposition : **option A**, avec le petit développement (une future
version). C'est le matériel le plus simple à trouver et à remplacer, et
l'émulateur à 2 joueurs fonctionne déjà avec. L'option C évite tout
développement si on préfère ne rien toucher au logiciel.

Un **port USB en façade** permet toujours de brancher la manette Super NES
actuelle en plus.

### 4.4 À la fermeture

Le manche dépasse d'environ 3,5 cm du plateau. Deux solutions, à
combiner :

- un **couvercle assez profond** (≈ 8 cm) : écran (4–5 cm) + vide devant
  le plexi de l'écran ;
- des **boules de manche dévissables**, rangées dans le bac à cartes pour
  le transport.

Une **mousse de 1 cm** collée sur le plexi de l'écran évite tout contact.

## 5. Le lecteur NFC et les cartes

- Le lecteur **OMNIKEY** actuel est collé **sous le plateau**, au centre
  de la zone « carte ». Il lit à quelques centimètres : à travers 6 mm de
  bois + 2 mm de plexi, ça doit passer, **mais c'est le premier test à
  faire** (§ 10).
- **Aucun métal** à moins de 3 cm du lecteur : ni vis, ni équerre, ni
  aluminium, ni le boîtier du PC.
- On garde une **petite fenêtre** (ou un guide de lumière) pour voir le
  voyant du lecteur : l'enfant voit que sa carte est lue.
- **Les cartes** : cartes NFC au format carte bancaire (type MIFARE ou
  NTAG), comme les tags actuels. Chaque carte porte :
  - au recto, la **photo ou le dessin** de l'objet, **sans le mot** (c'est
    le jeu : retrouver l'objet à partir du mot annoncé) ;
  - au verso, un **numéro** pour vérifier qu'il n'en manque pas à la fin
    du stand.
- Le **bac encastré** tient 30 à 50 cartes. Les objets réels avec un tag
  collé dessous continuent de marcher.
- Côté logiciel : **rien à changer**, une carte est un tag comme un
  autre (*Admin > Objèctes & tags*).

## 6. L'écran

- Un **moniteur de bureau 24″** du commerce, **sans son pied**, vissé par
  ses trous **VESA** sur une traverse en bois du couvercle.
- Préférer :
  - une dalle **mate** (reflets des stands) et lumineuse ;
  - une **alimentation intégrée en 230 V** (un câble de moins) ;
  - l'entrée **HDMI** ;
  - un poids léger (≈ 3 kg sans pied).
- Une **plaque de plexi 3 mm** devant la dalle la protège des doigts et
  des chocs.
- Les câbles HDMI et secteur passent par la **charnière** avec une boucle
  de mou, attachés pour ne pas être pincés à la fermeture.
- Côté logiciel : rien à changer, la résolution est déjà forcée par
  `install.sh` (`xrandr --auto`).

## 7. Sous le plateau : PC, courant, son, air

Maquette `3-interieur.png`.

### 7.1 Courant

- **Une prise secteur châssis** (IEC, avec interrupteur et fusible) sur le
  côté droit, puis une **petite multiprise** fixée au fond pour l'écran,
  le PC et le hub USB.
- **Démarrage** : régler le BIOS du PC sur *« Restore on AC power loss :
  On »*. L'interrupteur allume tout, la borne démarre seule.
- **Arrêt** : on prolonge le bouton marche du PC jusqu'à la façade.
  Debian éteint proprement sur un appui ; on coupe l'interrupteur quand
  l'écran est noir. Couper directement le courant reste possible, mais
  c'est la base de données qui risque d'en souffrir.
- **Sécurité** : le 230 V reste dans le compartiment fermé, aucun fil
  apparent, câbles fixés au fond.

### 7.2 Le PC

- Le **mini-PC actuel**, posé à plat et vissé au fond, loin du lecteur
  NFC.
- Un **hub USB alimenté** regroupe : lecteur NFC, cartes encodeur, son,
  ports de façade.
- **2 ports USB de façade** (rallonges à visser) : clé USB pour la mise à
  jour ou l'import / export, manette en plus.

### 7.3 Le son

- Les haut-parleurs intégrés des moniteurs sont faibles. Proposition :
  **2 haut-parleurs 3–5 W** sous les grilles du plateau, avec un **petit
  ampli 5 V** branché sur la sortie jack du PC (ou des enceintes USB).
- La **prise casque USB** en façade (rallonge) profite de la bascule
  automatique de la v1.7 : on branche le casque, le son passe dessus.

### 7.4 L'air

- Valise fermée sur un stand au soleil, ça chauffe. Un **ventilateur
  80 mm en 5 V** souffle l'air frais par une grille à gauche (avec filtre
  mousse), l'air chaud sort par une grille à droite.
- Un PC sans ventilateur (processeur basse consommation) est un plus.

### 7.5 Maintenance

- Le plateau se relève sur une **charnière piano** avec une béquille (ou
  se dévisse avec 4 vis quart de tour).
- Les boutons sont branchés avec des **cosses** : un bouton cassé se
  change en 2 minutes.

## 8. Transport

- Poids estimé de la version de référence : **11 à 13 kg** (valise bois
  5–6 kg, écran 3 kg, commandes 1,5 kg, PC et alimentations 1,5 kg).
- **Une poignée solide** sur le dessus ; en option, **2 roulettes** et une
  poignée trolley sur la tranche.
- Les cartes, les boules de manche et le câble secteur voyagent dans la
  valise (bac à cartes + une pochette dans le couvercle).

## 9. Budget, ordre de grandeur

Hors mini-PC et lecteur OMNIKEY, déjà là. Prix à vérifier au moment de
commander.

| Poste | Ordre de grandeur |
|---|---|
| Valise (contreplaqué + quincaillerie, ou valise alu) | 80 – 150 € |
| Écran 24″ | 100 – 160 € |
| Kit arcade 2 joueurs (2 manches, ≈ 20 boutons, encodeurs) | 40 – 80 € |
| Haut-parleurs + ampli | 15 – 35 € |
| Prise châssis, multiprise, hub USB, rallonges de façade | 40 – 70 € |
| Ventilateur, grilles, compas, charnière piano, pieds | 25 – 45 € |
| Plexi (écran + plateau) | 25 – 50 € |
| Vinyle imprimé du plateau et décor extérieur | 30 – 70 € |
| 50 cartes NFC + impression | 25 – 60 € |
| **Total** | **≈ 380 – 720 €** |

## 10. Par où commencer

1. **Test NFC** (gratuit, à faire en premier) : poser une chute de bois
   de 6 mm + un plexi sur le lecteur OMNIKEY, et vérifier dans
   `/dev/panel` ou la découverte d'objets qu'une carte est bien lue, et à
   quelle distance.
2. **Choisir l'écran**, puis noter ses cotes exactes : elles fixent celles
   de la valise.
3. **Maquette à taille réelle du plateau** : imprimer `2-plateau.png` à
   l'échelle (ou le tracer sur un carton) et faire jouer deux enfants
   dessus, pour vérifier les écarts entre les mains.
4. Trancher les questions du § 11, puis commander.
5. Fabriquer la caisse, puis le plateau ; câbler ; régler les boutons
   dans *Configuracion > Manette*.

## 11. Questions à trancher

1. **Taille** : version de référence avec écran 24″, ou plus petite ?
2. **Valise** : caisse en contreplaqué faite sur mesure, ou valise
   aluminium du commerce ?
3. **Électronique des boutons** (§ 4.3) : deux cartes « manette » avec un
   petit développement (option A), ou une carte « clavier » sans
   développement (option C) ?
4. **Nombre de boutons** : 6 par joueur (jeux Super NES), ou 4 suffisent
   (NES, Mega Drive, jeux occitans) ?
5. **Cartes** : remplacent-elles complètement les objets réels, ou les deux
   cohabitent ?
6. **Son** : haut-parleurs dans le plateau (proposé), ou de chaque côté de
   l'écran dans le couvercle ?
7. **Options** : roulettes, fermetures à clé, liseré lumineux autour de la
   zone carte ?

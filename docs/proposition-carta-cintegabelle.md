# Proposition : « Ont es ? » — jeu de la carte de Cintegabelle

Proposition avant développement. Les maquettes sont dans `docs/maquettes/carta/`. La carte qu'elles montrent est un **plan provisoire dessiné à la main** : ce n'est pas la vraie carte. Les phrases en occitan sont **à faire relire** par l'équipe de la Calandreta.

## Le principe

1. La borne **dit** une phrase en occitan : « Aquí crompi lo pan. ». Au début, on l'entend sans la voir (`1-debut-ecoute.png`).
2. Le joueur déplace un viseur sur la carte (manette ou flèches), puis valide avec **1 « aquí ! »**.
3. À la **moitié du temps**, la phrase s'écrit, comme l'indice de Qué ausisses ? : occitan en grand, français en petit (`2-indici-moitie.png`).
4. **Trouvé** : le lieu s'allume, son nom est **écrit et dit** (« La bolangeriá » / la boulangerie). On gagne +2 avant l'indice, +1 après (`3-trobat.png`).
5. **Raté** ou temps écoulé : la borne montre le bon lieu avec une flèche, dit son nom et rappelle ce qu'on avait choisi (`5-error.png`).
6. 8 lieux par partie, tirés au hasard. Écran de fin, recòrds et événements : comme les autres jeux.

Nom proposé : **« Ont es ? »** (« Où est-ce ? »). Autre idée : « Passejada a Cintagabèla ».

## Plusieurs coiffeurs (ou deux bars…)

Proposition : un **type de lieu** (« lo perruquièr ») peut avoir **plusieurs points** sur la carte, et **chacun est une bonne réponse**. Une fois trouvé, tous les points du type s'allument. La borne dit « I a 2 perruquièrs a Cintagabèla : totes dos son bons ! » (`4-dos-perruquiers.png`).

- Chaque point peut avoir son nom affiché (« Cò de Marta ») et une photo de la devanture, en option.
- Autre solution, plus difficile : une phrase propre à chaque commerce (« lo perruquièr de la plaça »). Je la déconseille pour les petits.

## Niveaux de difficulté (réglage du jeu)

- **Facile** : les lieux sont des pictogrammes visibles (🥖 ✂️ 🏛️…). Il suffit de reconnaître le bon.
- **Normal** (maquettes) : tous les lieux sont des **points blancs identiques**. Il faut savoir où se trouve la boulangerie.
- **Difícil** : aucun point. Il faut viser le bon endroit sur la carte (zone de tolérance réglable).

Autres réglages : temps par lieu (15 / 20 / 30 s), nombre de lieux par partie (5, 8, 10, tous), indice à la moitié (oui / non).

## Phrases proposées (à relire)

| Lieu | Phrase (dite puis écrite) | Nom dit à la fin |
|---|---|---|
| Boulangerie | Aquí crompi lo pan. | La bolangeriá |
| Boucherie-charcuterie | Aquí crompam la carn e lo saucissòt. | La maselariá |
| Salon de beauté | Aquí me fan bèla. | Lo salon de bèutat |
| Mairie | I trobam la sala dels maridatges. | L'ostal de comuna |
| École maternelle | Aquí los pichons fan la sièsta. | L'escòla mairala |
| École primaire | Aquí apreni a legir e a comptar. | L'escòla primària |
| Collège | Los grands i van après l'escòla. | Lo collègi |
| Calandreta | Aquí aprenèm en occitan ! | La Calandreta |
| Vendeur de journaux | Aquí crompi lo jornal. | Lo marchand de jornals |
| Banque | Aquí meti mos sòus. | La banca |
| Pizzeria | Aquí manjam una pizza. | La pizzariá |
| Bar | Aquí bevèm un cafè. | Lo bar |
| Restaurant | Aquí dinnam lo diumenge. | Lo restaurant |
| Coiffeur | Aquí me fan copar los pials. | Lo perruquièr |
| Fleuriste | Aquí crompi de flors. | La floristariá |

Plusieurs phrases par lieu sont possibles : une est tirée au hasard. Le jeu reste ainsi varié d'une partie à l'autre.

## Ce dont j'ai besoin

1. **La carte**, au choix :
   - un export d'**OpenStreetMap** du centre de Cintegabelle : libre, avec la mention « © les contributeurs d'OpenStreetMap » ;
   - un **plan dessiné par les enfants**, scanné : plus joli et plus « à nous ». Il faut alors qu'il soit assez juste.
   - Format idéal : une image d'environ 2400 × 1200 pixels, cadrée sur le centre-bourg.
2. **La liste des lieux réels**, avec leur position (je les placerai sur la carte, ou on les place ensemble dans l'admin), et les **noms des commerces** à afficher, s'il faut les afficher.
3. **Les phrases** relues en occitan, et les **enregistrements** : la phrase, et le nom du lieu. Ils peuvent être faits par les enfants, comme pour les objets.
4. En option : une **photo de chaque devanture**, montrée quand on trouve le lieu.
5. Le choix du **nom du jeu** et du **niveau** par défaut.

## Côté admin (`6-admin-carta.png`)

Une page **« Carta de Cintagabèla »** :
- on change l'image de la carte ;
- on clique sur la carte pour poser un lieu, et on le glisse pour le déplacer ;
- pour chaque type de lieu : phrase(s) en occitan et en français, nom, les deux sons, et un ou plusieurs points (nom et photo par point) ;
- les lieux partent dans l'export du contenu, comme le reste.

## Pistes pour plus tard

- **Ma tornada** : un parcours (« vai a la bolangeriá, puèi a la banca… ») où l'on enchaîne les lieux.
- **Version maleta** : une carte imprimée posée sur la maleta, avec un tag NFC sous chaque lieu. On répond en posant un pion sur le lieu.
- D'autres cartes plus tard (le village d'à côté, la Calandreta de l'intérieur) : l'admin le permettra facilement.

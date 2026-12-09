# Proposition : « Ont es ? » — jeu de la carte de Cintegabelle (Senta Gabèla)

Proposition avant développement. **« Ont es ? »** reste le nom de code. Les maquettes sont dans `docs/maquettes/carta/`, et leur source (HTML + carte SVG) dans `docs/maquettes/carta/src/`.

- La carte est **générée à partir des vraies données OpenStreetMap** (701 bâtiments, les rues avec leurs noms, l'Ariège, les parcs, le cimetière, les stades), aux couleurs de la Maleta (`0-carta-senta-gabela.png`) : fond crème, rues blanches cernées d'encre, la D35 et la D25 en jaune, l'Arièja en bleu, verts pour les parcs et les stades, textes en Unbounded/Manrope.
- Le script `src/render.py` refait la carte à partir d'un export `.osm` : on peut la régénérer quand OSM est mis à jour, ou faire un autre village.
- Mention obligatoire, affichée en bas de la carte : « © les contributeurs d'OpenStreetMap » (licence ODbL).
- Les rues gardent leur **nom officiel** (celui des plaques). Les phrases en occitan sont **à faire relire** par l'équipe de la Calandreta.
- Les lieux à trouver (écoles, collège, mairie…) ne sont **pas écrits** sur la carte, sinon il suffirait de lire. Seuls les repères (Arièja, parc Rivals, estadi, glèisa, pont, cementèri…) sont nommés.

## Le principe

1. La borne **dit** une phrase en occitan : « Aquí crompi lo pan. ». Au début, on l'entend sans la voir (`1-debut-ecoute.png`).
2. **Les pictogrammes de tous les lieux sont toujours affichés** (🥖 ✂️ 🏛️…). Sans eux, c'est impossible si l'on n'est pas de la commune. Le joueur déplace le viseur ; le picto survolé grossit (`2-indici-moitie.png`). Il valide avec **1 « aquí ! »**.
3. À la **moitié du temps**, la phrase s'écrit : occitan en grand, français en petit.
4. **Trouvé** : le lieu s'allume, son nom est **écrit et dit** (« La bolangeriá » / la boulangerie). On gagne +2 avant l'indice, +1 après (`3-trobat.png`).
5. **Raté** ou temps écoulé : la borne allume le bon lieu, dit son nom et rappelle ce qu'on avait choisi (`5-error.png`).
6. 8 lieux par partie, tirés au hasard. Écran de fin, recòrds et événements : comme les autres jeux.

## Les lieux trouvés dans OpenStreetMap

Neuf lieux du jeu sont déjà dans OSM, à leur vraie adresse. Sur la carte, un **point rouge** marque la vraie porte.

| Lieu du jeu | Dans OpenStreetMap |
|---|---|
| Mairie | Mairie de Cintegabelle |
| Boulangerie | « La Boulangerie », rue de la République, près de la mairie (la seule de la commune) |
| Boucherie | Boucherie Alex, rue de la République |
| Coiffeur | L'atelier de coiffure |
| Banque | Crédit Agricole |
| École maternelle | École maternelle Marie-Louise Ycart |
| École primaire | École élémentaire Roger Ycart |
| Collège | Collège Lionel Jospin |
| Calandreta | Calandreta del país sud Tolosan, impasse de l'Autan |

**Absents d'OSM** : bar, pizzeria, restaurant, fleuriste, marchand de journaux, salon de beauté. Ils sont en **pointillés** sur `0-carta-senta-gabela.png`, à des positions provisoires : ils seront ajoutés avec leur nom dans l'admin.

OSM indique aussi une 2ᵉ boulangerie, sans nom, plus bas dans la rue de la République : elle n'existe pas (ou plus). Je l'ai retirée du jeu ; on pourra la corriger dans OpenStreetMap.

OSM connaît aussi la pharmacie, la poste, l'épicerie « Utile », le cinéma, la salle des fêtes, la gendarmerie et les pompiers : ce sont autant de lieux possibles en plus.

**Le centre est très dense** : la boulangerie, la boucherie, la pharmacie et la mairie sont presque porte à porte. Les pictos sont donc **écartés en éventail** autour du centre, reliés par un trait à la vraie porte. Je propose que l'admin le fasse toute seule, avec la possibilité de déplacer un picto à la main.

**Les noms de boutiques** dans les maquettes viennent d'OSM. Ils ne sont là que pour l'exemple : **aucun commerçant n'est partenaire à ce jour**, il faudra leur demander leur accord avant d'afficher leur nom et leur logo.

## Les commerçants partenaires (sponsoring)

Quand on trouve un commerce, la bulle affiche, sous le nom du lieu, un bandeau **« Comerçant partenari »** (`3-trobat.png`) :
- le **nom de la boutique** (« Boucherie Alex »), son **logo** et une **adresse courte** ;
- en option, un **son** avec le nom de la boutique, dit après le nom du lieu ;
- en option, la **photo de la devanture**.

Le bandeau se règle point par point : un commerce non partenaire affiche seulement son nom, sans logo. Un lieu public (mairie, école, Calandreta) n'a pas de bandeau.

Idées à valider :
- un écran « Mercé a nòstres partenaris » dans la veille (diaporama), avec les logos ;
- une période de partenariat (du… au…) pour les commerces qui participent pendant une fête ou un événement.

## Plusieurs lieux du même type (deux coiffeurs, deux bars…)

Un **type de lieu** (« lo bar ») peut avoir **plusieurs points**, et **chacun est une bonne réponse**. Cela servira quand on ajoutera les lieux manquants.
- Une fois trouvé, tous les points du type s'allument. Chacun montre le nom de sa boutique.
- La borne dit « I a 2 bars a Senta Gabèla : totes dos son bons ! ». Ce message se règle dans le type de lieu.
- Le bandeau partenaire s'affiche pour le point visé ; les autres ont une simple étiquette avec leur nom.

## Difficulté (réglages du jeu)

Les pictogrammes étant toujours visibles, les anciens niveaux « points cachés » disparaissent. La difficulté se règle avec :
- le **temps par lieu** (15 / 20 / 30 s) ;
- l'**indice écrit** à la moitié du temps (oui / non), ou dès le début pour les petits ;
- le **nombre de lieux** par partie (5, 8, 10, tous) ;
- le mode **« Petits »** : le nom du lieu s'écrit sous le picto quand le viseur passe dessus.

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

## L'administration du jeu

Une vraie rubrique **« Ont es ? »** dans l'admin, avec cinq pages. **Tout se crée, se modifie et se supprime soi-même**, sans moi.

1. **Lòcs** — la liste de tous les points (`7-admin-locs.png`) :
   - recherche par lieu ou boutique, filtres (partenaires, sons manquants, inactifs) ;
   - par ligne : picto, type, boutique affichée, nombre de phrases, sons enregistrés, partenaire, actif ;
   - actions : modifier, voir sur la carte, supprimer, **+ Ajouter un lieu**.
2. **Carta** — la carte (`6-admin-carta.png`) :
   - on clique pour poser un point, on le glisse pour le déplacer ;
   - à droite, la fiche du point : nom de la boutique, adresse, logo, photo, son du nom, « comerçant partenari », « point actif » ;
   - on peut changer le fond de carte (une nouvelle image) et recadrer.
   - un bouton **« Importer depuis OpenStreetMap »** pose d'un coup les commerces et écoles connus d'OSM ; on n'a plus qu'à compléter.
3. **Tipes de lòcs** — les catégories (`8-admin-tipe.png`) :
   - nom en occitan et en français, son du nom ;
   - **pictogramme** à choisir dans une grille, ou une image (dessin des enfants) ;
   - phrases (autant qu'on veut), chacune avec son texte français et son son, enregistré à la borne ou envoyé en fichier ;
   - message quand il y a plusieurs points, et la liste des points de ce type.
   - On peut créer de nouveaux types (pharmacie, poste, médiathèque…).
4. **Partenaris** — les commerçants partenaires : logos, période, et l'écran de remerciement de la veille.
5. **Reglatges** — temps, indice, nombre de lieux, mode « Petits », recòrds.

Tout part dans l'**export du contenu** (Transfert), comme les objets et les événements : on peut préparer la carte sur une maleta et la copier sur une autre.

## Ce dont j'ai besoin

1. **Valider la carte** (`0-carta-senta-gabela.png`) : le cadrage (du collège à la Calandreta, jusqu'au pont), les couleurs, les repères nommés.
2. **Les lieux manquants** (bar, pizzeria, restaurant, fleuriste, marchand de journaux, salon de beauté) et les noms des boutiques : **tu les ajouteras toi-même** dans l'admin. Pour chaque commerce : s'il veut être **partenaire**, avec son **logo**. On peut aussi les ajouter dans OpenStreetMap : tout le monde en profite.
3. **Les phrases** relues en occitan, et les **enregistrements** : la phrase, le nom du lieu, et en option le nom de la boutique. Les enfants peuvent les faire, comme pour les objets.
4. En option : une **photo de chaque devanture**.
5. Le **nom définitif** du jeu (« Ont es ? » en attendant).

## Pistes pour plus tard

- **Ma tornada** : un parcours (« vai a la bolangeriá, puèi a la banca… ») où l'on enchaîne les lieux.
- **Version maleta** : une carte imprimée posée sur la maleta, avec un tag NFC sous chaque lieu. On répond en posant un pion sur le lieu.
- D'autres cartes plus tard (le village d'à côté, la Calandreta de l'intérieur) : l'admin le permettra facilement.

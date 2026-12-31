# La Maleta Occitana

Borne ludique pour faire découvrir l'occitan et les écoles Calandreta
(objets NFC, jeux, quiz, diaporama). Ce dépôt contient :

| Dossier | Contenu |
|---|---|
| `maleta-occitana/` | L'application elle-même — **version standard** pour la borne (petit PC Debian + lecteur NFC + manette), installée par `install.sh`. Détails, historique des versions : [`maleta-occitana/README.md`](maleta-occitana/README.md). |
| `desktop/` | Le lanceur de la **version démo** : la même application dans une simple fenêtre, sur n'importe quel PC Windows ou Linux. |
| `packaging/` | Construction de l'exécutable Windows (PyInstaller), du paquet `.deb` Linux et de l'archive de la borne. |
| `.github/workflows/` | Construction et vérification automatiques des trois, publiés dans les **Releases** du dépôt. |
| `tests/` | Tests automatiques (export / import, clavier et souris de la démo). |
| `docs/` | [Guide import / export pour la borne](docs/import-contenu-version-prod.md) (+ patch pour une borne restée en v1.11) et [modèles CSV](docs/modeles-csv/) pour écrire le contenu dans un tableur. |

## Version borne (Debian)

L'archive `maleta-occitana-v<version>.zip` (page **Releases**) s'installe
et se met à jour exactement comme les précédentes, sans perdre le contenu
déjà saisi :

```bash
unzip -o maleta-occitana-v1.37.zip -d ~
cd ~/maleta-occitana
sudo bash install.sh
```

**Depuis la v1.37 : mise à jour en un clic** — *Admin > Mesa a jorn*
compare la version de la borne à la dernière publiée sur GitHub
(publication `demo-latest` de ce dépôt) et l'installe : téléchargement,
vérification de l'empreinte SHA-256 annoncée par GitHub, sauvegarde du
contenu, puis `install.sh` rejoué automatiquement ; si l'installation
échoue, l'ancienne version est réinstallée. La borne doit être connectée à
Internet (Wi-Fi). La toute première fois, faire la mise à jour à la main
ci-dessus (elle installe le programme de mise à jour,
`/usr/local/sbin/maleta-maj`, seul autorisé à s'exécuter en root depuis
l'appli). Journal : `/var/log/maleta-maj.log`. Pour suivre une autre
publication (ex. une version stable `v1.4`) : `MAJ_ETIQUETTE=v1.4` dans
`/etc/default/maleta-maj`.

Depuis la v1.2 elle a, comme la démo, la page **Admin > Exportar /
Importar** (export, import d'un export de la démo) et, depuis la v1.21,
l'import de **fichiers CSV** (voir plus bas).

## Quiz et Duèl : une seule liste de questions (v1.41)

Le **Duèl Occitan** (2 joueurs) utilise les questions du **Quiz Calandreta**
(*Admin > Quiz & Duèl*). Pour chaque question, il garde la bonne réponse et
une des deux mauvaises, tirée au hasard. Les questions propres au Duèl des
anciens exports sont ignorées à l'import, sans erreur. Les boutons de la
manette restent propres à chaque jeu.

## « Ont es ? » : partir des phrases (v1.99)

![Le nom du lieu avant de valider](docs/captures/v1.99/1-nom-du-lieu.png)

- **Sur la borne** : pictos plus petits, plus de petite calandreta autour du
  curseur. On voit d'abord le **nom du lieu** en occitan (en français aussi
  quand la phrase est écrite), puis on valide avec le bouton 1, « Aquí ! » ou un
  second toucher. Toutes les bonnes réponses s'allument avec leur nom.
- **Admin > Ont es ? > Frasas** : la liste des phrases, avec leur son et leurs
  lieux. Pour chaque phrase, on choisit une ou plusieurs bonnes réponses sur la
  carte ou dans une liste. Un lieu peut servir à plusieurs phrases.
- **Carte agrandissable** (×1 à ×8) : molette, pincement ou boutons ; on glisse
  le fond pour se déplacer, et les flèches du clavier ajustent le lieu choisi.
- L'onglet « Tipes de lòcs » disparaît : picto, noms et son sont dans la fiche
  du lieu, avec des modèles tout prêts.
- Le contenu de la v1.98 est repris au premier démarrage : chaque phrase reçoit
  tous les lieux de son ancien type. Les anciens exports restent importables.
  Une borne en v1.98 ou avant ne lit pas la partie carte d'un export v1.99.

![Liste des phrases](docs/captures/v1.99/4-frasas.png)

## Corrections et « Santat de la borna » (v1.98)

![Tableau de bord](docs/captures/v1.98/1-tableau-de-bord.png)

- **Tableau de bord** : ce qu'il faut regarder avant d'ouvrir le stand (jeu au
  menu mais pas jouable, phrases sans enregistrement, fichiers introuvables,
  code admin d'origine, mise à jour interrompue, lecteur NFC, espace disque,
  dernière sauvegarde avec un bouton pour en faire une), puis les 8 jeux.
- **Ont es ?** : une phrase enregistrée s'écoute, et son texte n'apparaît qu'à
  la moitié du temps. Une phrase sans enregistrement s'écrit tout de suite
  (1 point, pas de points doublés). L'option « petits » garde le texte dès le début.
- **Import d'Ont es ?** : « Ajouter » garde les lieux de la borne, ajoute ceux
  qui manquent et complète les sons ou logos vides. « Remplacer » prend la
  carte du fichier, après une sauvegarde.
- **Jeux** : score de Calandreta golut plus jamais rogné ; indice de Tròba
  effacé au mot suivant ; Tròba sans limite de temps revient au menu après
  3 min sans objet posé ; un objet posé pendant l'écran de fin ne fait plus
  perdre un recòrd ; appuis ignorés pendant la première seconde de cet écran ;
  fichier illisible dans Escota occitan : retour à la liste avec un message.
- **Événement avec un autre thème** : l'écran attend la fin de la partie.
- **Étiquettes** supprimées, fusionnées ou réimportées : les réglages des jeux
  et des événements suivent.
- **Sauvegardes** (`sauvegardes/`) : écrites directement sur le disque, sans
  les médias avant une mise à jour (« -textes- »). Les 10 plus récentes sont
  gardées, moins si elles dépassent 2 Go ensemble (jamais moins de 2). Elles ne
  contiennent pas les recòrds, les statistiques ni les réglages des jeux.
- **Mise à jour** interrompue par une coupure de courant : elle peut être relancée.
- **Affichage** : menu lisible avec 8 jeux et plus, onglets d'« Ont es ? » en
  thème Nuèch, clic sur tous les écrans de fin (démo), logos d'événements
  marqués « utilisés » dans la Mediatèca.

## Calandreta golut revu (v1.95 à v1.97)

- **Alouette plus petite** (environ 2/3 de sa taille d'avant) : elle attrape
  avec la tête et le bec, plus avec tout le corps. Il y a plus de place pour
  éviter les objets.
- **S'aparar** : bouton 2 (le B du Quiz), flèche bas, ou toucher l'alouette.
  Elle met ses ailes sur la tête pendant 0,8 s. Ce qui tombe dessus rebondit
  (« PAF ! »), sans point ni pénalité. Ensuite il faut attendre 2 s (jauge
  sous l'alouette). Réglage on/off dans *Configuracion > Jòcs > Calandreta
  golut*.
- **Apparitions équitables** : un mauvais objet ne tombe jamais collé à un bon
  objet qui touche le sol au même moment.
- **Nouveau mot au centre** : le jeu se fige 1,6 s (le chrono aussi). Le mot
  arrive en grand et il est dit, puis la carte file vers le bandeau, qui
  clignote. Seul le mot occitan est montré, ni son dessin (v1.96) ni sa
  traduction française (v1.97) : ce serait donner la réponse. Les objets de l'ancien mot partent en fumée.

## Ont es ? : le jeu de la carte du village (v1.94)

Nouvelle tuile **Ont es ?** : la carte de Senta Gabèla (tirée d'OpenStreetMap)
avec un picto par lieu. La borne dit une phrase (« Aquí crompi lo pan. ») ;
avec les flèches, le viseur saute de picto en picto, et **Valider** répond.
Le nom du lieu visé s'affiche avant de valider. On peut aussi toucher un picto
sur l'écran : une fois pour voir son nom, une seconde fois pour valider.
Bouton 2 : réécouter.

- La phrase s'écrit à la moitié du temps (indice). Avant l'indice, une bonne
  réponse vaut 2 points, après elle vaut 1.
- Une phrase peut avoir plusieurs bonnes réponses (deux coiffeurs) : elles
  s'allument toutes, avec leur nom, et un message le dit.
- Si c'est trouvé, la borne écrit et dit le nom du lieu, puis le nom du
  commerce. Pour un **partenaire**, elle montre aussi son logo et son adresse.
  Si c'est faux, elle montre le bon lieu et ce qui a été choisi.
- Il faut au moins 3 phrases jouables (actives, avec un lieu actif placé sur la
  carte) et 3 lieux.

**Admin > Ont es ? (carta)** :

- **Frasas** : la liste des phrases, avec filtres (sans son, sans lieu, plusieurs
  réponses). Pour chaque phrase : textes, son (fichier ou micro), message et
  bonnes réponses.
- **Lòcs** : la liste des lieux, avec recherche et filtres (à placer, sans
  phrase, partenaires, OSM). Pour chaque lieu : picto, noms, nom du commerce,
  l'adresse, le nom dit (fichier ou micro), le logo, la photo et la période de
  partenariat.
- **Carta** : on agrandit la carte, on glisse les pictos, et leur point rouge pour la vraie porte.
  Un lieu « à placer » se pose d'un clic. On peut aussi écarter les pictos
  trop proches, changer le fond de carte (SVG, PNG, JPG ou WEBP) ou remettre
  celui d'origine.
- **OpenStreetMap** : on importe les commerces et écoles d'un cadre (lat, lon,
  largeur), par internet ou depuis un fichier `.osm` exporté du site. Le même
  écran peut redessiner le fond de carte. La mention « © les contributeurs
  d'OpenStreetMap » (licence ODbL) reste sur la carte.
- **Partenaris** : qui est partenaire, et la diapositive « Mercé a nòstres
  partenaris » dans la veille. Au départ, aucun commerce n'est partenaire :
  il faut d'abord l'accord de chacun.
- Les réglages sont dans *Configuracion > Jòcs > Ont es ?* : nombre de lieux,
  temps, indice, points doublés, mode petits (phrase écrite dès le
  début), bandeau des partenaires et recòrds.
- *Exportar / Importar* emporte toute la carte avec ses sons et images. À
  l'import, elle remplace celle de la borne.

Au départ, 11 lieux viennent d'OpenStreetMap. 6 restent à placer (journaux,
fleuriste, bar, salon de beauté, pizzeria, restaurant), et leur nom de
commerce est à saisir.

## Éteindre la maleta, Memòria des événements (v1.93)

- **Éteindre la maleta** (en bas de la barre de l'admin) : éteint ou
  redémarre proprement l'ordinateur de la borne. La règle système
  nécessaire est posée par la mise à jour. Rien ne s'éteint en démo ni en
  mode développement.
- **Eveniments** : choix des thèmes de la Memòria (tous les objets, villages,
  étiquettes) et des tailles (6 / 12 parelhs). Plusieurs étiquettes possibles
  pour Tròba l'objècte, Calandreta golut et Qué ausisses ?.

## Eveniments, Recòrds et jeux revus (v1.92)

- **Qué ausisses ?** : un temps par mot (10, 15, 20 ou 30 s ; 20 par défaut).
  Le mot écrit n'apparaît qu'à la moitié du temps, comme un indice 💡 :
  +2 ponches avant l'indice, +1 après. Option : tirets « lo _ _ _ ».
- **Calandreta golut** : nouveau décor (collines, village, clocher), alouette
  redessinée avec son écharpe, ombres des objets, « 3, 2, 1… Zo ! », barre
  de temps par manches.
- **Configuracion > Recòrds** : tous les scores, filtrés par période, jeu ou
  initiales. On peut supprimer une journée ou une sélection, corriger des
  initiales, remettre à zéro. Une sauvegarde est faite avant chaque
  effacement, et on peut la remettre. Réglages : durée de conservation
  (1 mois à 2 ans) et initiales refusées (remplacées par « ??? »). Export CSV.
- **Configuracion > Eveniments** : une fête ou un salon, préparé à
  l'avance. Pendant ses dates (ou entre « Démarrer » et « Terminer ») :
  - bandeau en haut de l'écran (en occitan, 5 couleurs), caché pendant les
    parties ;
  - seulement les jeux choisis, avec un jeu mis en avant « 🏆 Concors ! » ;
  - thème de la borne au choix ;
  - un classement propre à l'événement, à la place de « Uèi », avec l'icône
    🏆 Recòrds dans le menu ;
  - photos de la veille, phrase des écrans de fin, et durée ou nombre de
    questions des jeux propres à l'événement.

  Un seul événement à la fois : les dates qui se chevauchent sont refusées.
  Les événements passés gardent leur bilan, avec un lien vers leurs
  statistiques. Dupliquer refait la même fête à d'autres dates. Les
  événements partent dans l'export du contenu, sans leurs scores.

## Calandreta golut et Qué ausisses ? (v1.9)

Deux nouveaux jeux dans le menu (réglages : *Configuracion > Jòcs*).

**Calandreta golut** (l'alouette vorace).
- Le mot occitan s'affiche et se fait entendre. L'alouette (◀▶, bouton 1 pour sauter) attrape les dessins qui y correspondent.
- Durée de la partie : 1 minute par défaut (30 s à 2 min), en tours de 8 s qui accélèrent.
- Points :
  - +10 par bon objet ;
  - −5 par mauvais objet ;
  - **sèria** dès 3 bons d'affilée : bonus de 5 × la série ;
  - +5 quand aucun bon objet du tour n'a été manqué.
- Seuls les objets avec un **dessin pour les jeux** validé (PNG transparent, *Objèctes > Dessin pour les jeux*) tombent ; il en faut au moins 3. Les étiquettes peuvent limiter le choix.
- Avec le clavier ou une manette branchée sur le PC de la borne, on peut garder la direction appuyée. Le saut peut être désactivé.

**Qué ausisses ?**
- La borne prononce un mot.
- Avec la variante **images**, on choisit parmi 4 images (A–D).
- Avec la variante **NFC**, on pose sur la maleta l'objet entendu.
- Le bouton 2 fait réécouter. Le mot écrit apparaît au bout de 5 s.
- Une partie compte 10 mots par défaut (5 à 20). Le temps total départage les joueurs pour les recòrds.
- Objets utilisés : ceux qui ont un son et une image (au moins 4), ou un son et un tag NFC (au moins 2).

Les deux jeux ont leurs **recòrds** (à activer, comme les autres).

## Escota occitan (v1.8)

Une tuile du menu pour écouter des sons et regarder des vidéos en occitan :
chansons, contes, entretiens…

- **Admin** : *Contengut > Escota occitan*.
  - Fichiers acceptés : mp3, ogg, wav, m4a (son), mp4, webm (vidéo).
  - Une vignette est facultative. Sans vignette, la carte prend une couleur
    et une icône selon la rubrique.
  - Paroles ou résumé facultatifs, affichés pendant l'écoute.
  - Rubriques de départ : Cançons, Contes, Vidèos, Entrevistas. On peut en
    ajouter, en renommer ou en supprimer. Deux rubriques ne peuvent pas avoir
    le même nom (accents et majuscules ne comptent pas).
- **Borne** :
  - ◀▶ choisit, ▲▼ change de rubrique, 1 lance l'écoute.
  - Pendant l'écoute : 1 met en pause, ◀▶ recule ou avance de 10 s, ▲▼ fait
    défiler les paroles, retour revient à la liste.
  - Pas de retour automatique au menu pendant l'écoute. En pause, retour au
    menu après 3 minutes.
- Chaque écoute compte dans les statistiques. Le contenu part dans l'export
  (et dans le tableur `escota_items.csv`).

## Recòrds (v1.8)

À activer jeu par jeu, dans l'onglet **Recòrds** de la rubrique du jeu
(*Configuracion > Jòcs e interfàcia > Régler →*). Ils sont désactivés par
défaut.

- **Fin de partie** : le temps total passé à répondre s'affiche. Si le score
  entre dans le top 10 du jour, la borne annonce « Novèl recòrd ! ».
- **Initiales** : jusqu'à 4 lettres.
  - ▲▼ change la lettre, ◀▶ change de case, 1 valide.
  - Au clavier, on peut aussi taper les lettres directement.
  - Le bouton **2** passe : le score n'est pas inscrit.
- **Tableaux** « Uèi » et « De totjorn », par l'icône 🏆 du menu.
  - Classement : d'abord le score, puis le temps total le plus court.
  - Il y a un tableau pour Tròba, Ven de l'occitan, Quiz 1 joueur, Duèl
    (seul le gagnant est inscrit) et Memòria en 6 et en 12 paires.
- **Diaporama** : en option, une diapositive « Los melhors del jorn ».
- **Admin** : « Retirer » une ligne, remettre le jour à zéro, tout effacer.
- Les recòrds ne partent pas dans l'export, et sont gardés 2 ans.

## Memòria et Quiz regroupés (v1.8)

Le menu a désormais **4 tuiles** : Tròba, Ven de l'occitan, Memòria, Quiz.

- **Memòria** : on choisit d'abord le thème.
  - Les thèmes sont « Totes los objèctes », « Vilas e vilatges » (l'ancienne
    Memòria vilatge), et chaque étiquette qui a au moins 6 objets actifs
    avec image.
  - On choisit ensuite la taille de la partie. « 12 parelhs » n'est proposé
    que si le thème a au moins 12 éléments.
  - Pendant la partie s'affichent le **temps** (depuis la 1re carte) et les
    **séries** : 3 paires d'affilée = +100, 4 = +150, 5 = +200…
  - La fin de partie donne le **score** et son calcul :
    1000 − 25 par essai en trop − 4 par seconde + séries.
    Il ne descend jamais sous 0, et il est × 2 en 12 paires.
- **Quiz** : « 1 jogador » (le Quiz, 3 réponses) ou « 2 jogadors » (le
  Duèl). Ce sont les mêmes questions ; les boutons de chaque jeu restent
  séparés dans Manèta & clavièr. La rubrique Quiz de Configuracion règle les
  deux modes.

## Une rubrique par jeu (v1.8)

*Admin > Configuracion > Jòcs e interfàcia* : une carte par jeu, avec son
interrupteur (dans le menu ou arrêté), le résumé de son contenu et un lien
**Régler →** vers sa rubrique. Chaque rubrique a des onglets :

- **Réglages** : temps par question et nombre de questions par partie ;
- **Contenu** : la liste à remplir ;
- **Boutons** : son volet de Manèta & clavièr ;
- **Recòrds** : les scores du jeu.

Pour **Tròba l'objècte**, les réglages sont plus complets :

- temps par objet de 10 s à 2 min, ou sans limite (la barre de temps
  disparaît) ;
- nombre d'objets par partie : 3, 5, 8, 10, 15, 20 ou tous ;
- objets de certaines étiquettes seulement ;
- bouton « passer » activable ;
- indice facultatif : la 1re lettre du mot français, à la moitié du temps.

Les variables `MALETA_TROBA_SECONDS`, `MALETA_QUIZ_QUESTIONS`… restent les
valeurs par défaut.

## Étiquettes et dessins des objets (v1.8)

*Admin > Objèctes & tags > Etiquetas* : la liste officielle des étiquettes
(ex. *Nadal*, *Animals*). Une étiquette ne se crée qu'une fois : un nom
proche d'une étiquette existante (accents, majuscules, pluriel, faute d'une
lettre, nom français) est signalé avant création. On peut la renommer, la
fusionner dans une autre ou la supprimer. Un objet peut avoir plusieurs
étiquettes, choisies dans sa fiche (ou ajoutées / retirées à plusieurs objets
d'un coup depuis la liste). L'ancien champ « catégorie » n'est plus utilisé
ni exporté. Une étiquette avec au moins 6 objets actifs avec image deviendra
un thème de la Memòria.

Chaque objet peut aussi recevoir un **dessin pour les jeux** : un PNG à fond
transparent (vérifié à l'envoi). Seuls les objets dont le dessin est validé
(case cochée et fond transparent) tombent dans *Calandreta golut*.

L'export / import et les CSV (colonne `etiquettes`, noms séparés par des
virgules ; fichier `labels.csv`) transportent étiquettes et dessins.

## Statistiques d'utilisation (v1.4)

*Admin > Estadísticas* : ce qui a été joué sur la borne, **heure par heure**
(24 h), le **temps passé** sur chaque jeu et le **nombre de parties finies**.
Trois vues :

- vue d'ensemble ;
- journée (frise de toutes les parties, journal) ;
- détail par jeu, avec les questions les plus ratées pour la classe.

Encart du jour sur le tableau de bord, export CSV, bouton d'effacement.
Enregistrement automatique et anonyme (la borne ne sait pas qui joue).
Le détail est gardé 2 ans. Détail :
[cahier des charges](docs/cahier-des-charges-statistiques.md).

## Jeux cachés (Jòcs amagats, v1.3)

**v1.8 : arcade épinglée.** Un jeu rétro ou aprene peut aussi avoir sa
propre tuile dans le menu des visiteurs, après les jeux de la Maleta.

- Jeux rétro : colonne **Menu** de la bibliothèque. aprene : carte
  « Arcade épinglée » de *Jòcs amagats* (identifiant et mot de passe requis).
- La tuile lance directement la partie. En sortant, on revient au menu.
- **Durée de jeu maximale** : 5, 10, 20 min ou sans limite. Une minute avant
  la fin, « Encara una minuta ! » s'affiche sur les jeux rétro, puis la borne
  revient au menu.

Absents du menu des visiteurs, ils se lancent uniquement depuis
**Admin > Jòcs amagats** :

- **aprene** (borne et démo) : la compétition en ligne d'aprene, avec
  connexion automatique au compte compétition (identifiant et mot de passe
  à saisir une fois dans cette page). Le maître du jeu règle la partie au
  clavier et à la souris ; les joueurs peuvent répondre à la manette.
  **Échap deux fois** pour revenir à la Maleta.
- **Centre de jòcs** (borne) : émulateur NES, Super NES, Mega Drive et
  Atari 2600. Ajouter les jeux dans *Bibliotèca* (fichiers `.nes`, `.sfc`,
  `.smc`, `.md`, `.gen`, `.bin`, `.smd`, `.a26`, fournis par l'école — la
  Maleta n'en livre aucun), régler la manette dans *Manèta*, puis « Lancer
  le centre de jòcs ». **Échap** pour sortir. Les **jaquettes** sont
  cherchées automatiquement sur Internet (base libre de libretro, borne
  connectée au Wi-Fi) ; on peut aussi joindre une image du même nom que le
  jeu (`Sonic.md` + `Sonic.png`) ou en ajouter une à la main. Pour quitter
  un jeu : **Échap**, ou à la manette **Select + Start maintenus 1 s**
  (combinaison réglable dans *Manèta*).
- **Wi-Fi** (borne) : *Admin > Jòcs amagats > Réglages Wi-Fi*, pour qu'aprene
  soit joignable. Le reste de la borne fonctionne toujours sans réseau.

Après la mise à jour de la borne (`sudo bash install.sh`), **redémarrer la
borne** une fois. Détail : [cahier des charges](docs/cahier-des-charges-jocs-amagats.md),
[ce qu'il faut savoir côté aprene](docs/aprene-demandes.md).

## Administrer la borne depuis un autre PC (tunnel SSH)

Plutôt que de configurer la borne et d'écrire les questions sur son propre
écran (sans souris, avec un clavier de fortune), on peut ouvrir
l'administration de la borne **dans le navigateur d'un PC portable**, avec
un vrai clavier, le copier-coller et les fichiers du PC (CSV, photos, sons).

Par sécurité, l'appli de la borne n'écoute que sur la borne elle-même
(`127.0.0.1:5000`) : elle est invisible depuis le réseau. Un **tunnel SSH**
fait passer la connexion par une session SSH chiffrée et protégée par mot
de passe : pour le navigateur du PC, la borne apparaît alors comme
`http://localhost:5000`.

### 1. Préparer la borne (une seule fois)

Sur la borne (`Ctrl+Alt+F2` pour une console si le kiosque occupe l'écran,
`Ctrl+Alt+F1` pour revenir) :

```bash
sudo apt install -y openssh-server   # serveur SSH (pas installé par install.sh)
hostname -I                          # adresse IP de la borne, ex. 192.168.1.42
```

Pour se connecter, utiliser le compte créé à l'installation de Debian (celui
qui lance `sudo bash install.sh`). La borne et le PC doivent être sur le
**même réseau** (même box, même wifi, ou un câble entre les deux).

Astuce : `sudo apt install -y avahi-daemon` sur la borne permet ensuite
d'utiliser son nom au lieu de son adresse IP, ex. `maleta.local` (nom
donné à l'installation de Debian, affiché par `hostname`).

### 2. Ouvrir le tunnel depuis le PC

**Windows 10/11, Linux, macOS** — dans un terminal (sous Windows :
PowerShell ou « Invite de commandes », le client SSH est déjà installé) :

```bash
ssh -N -L 5000:localhost:5000 utilisateur@192.168.1.42
```

- `utilisateur` : le compte Debian de la borne, `192.168.1.42` : son
  adresse (ou `maleta.local`).
- Taper le mot de passe de ce compte (rien ne s'affiche pendant la saisie,
  c'est normal). À la première connexion, répondre `yes` pour accepter la
  borne.
- Ensuite la commande **ne rend pas la main : c'est normal**, le tunnel est
  ouvert tant que cette fenêtre reste ouverte. `Ctrl+C` pour le fermer.
- Si le port 5000 est déjà pris sur le PC (cas fréquent sur Mac, ou démo
  lancée en développement) : `ssh -N -L 8080:localhost:5000 …` puis
  utiliser `http://localhost:8080` dans la suite.

**Avec PuTTY (Windows)** : *Session* → Host Name = adresse de la borne ;
*Connection > SSH > Tunnels* → Source port `5000`, Destination
`localhost:5000`, bouton **Add** ; revenir à *Session*, **Save** pour la
réutiliser, puis **Open** et se connecter.

### 3. Utiliser la borne depuis le PC

Tunnel ouvert, dans le navigateur du PC :

| Adresse | Pour |
|---|---|
| `http://localhost:5000/admin` | **Administration** (code PIN de la borne) : objets, questions, vilatges, diaporama, Configuration, Exportar / Importar |
| `http://localhost:5000/` | **Voir l'écran de la borne** en direct (miroir) |

- **Écrire les questions** : directement dans les formulaires de l'admin,
  ou dans un tableur sur le PC puis *Exportar / Importar > Importar* (CSV,
  voir plus bas). Les photos et les sons s'envoient depuis le PC dans la
  fiche de chaque objet ou dans *Fotos & vidèos*.
- **Sauvegarder** : *Exportar / Importar > Telecargar l'export*, le .zip est
  enregistré sur le PC.
- **Configurer** : modèle d'interface, textes, bannière, code PIN. Pour
  réassigner un bouton de manette, cliquer « Réassigner » sur le PC puis
  appuyer sur le bouton de la manette **branchée sur la borne**.
- Après un changement d'apparence, de textes ou de touches, l'écran de la
  borne doit être rechargé : `F5` sur un clavier branché à la borne, ou à
  distance, dans une session SSH ordinaire (`ssh utilisateur@…`, sans
  `-N`) : `sudo systemctl restart getty@tty1` (relance l'affichage du
  kiosque, la borne revient sur l'accueil en quelques secondes).
- Attention, le miroir (`/`) n'est pas qu'un affichage : les touches
  tapées dans cette page pilotent **la vraie borne** (même partie, même
  écran que les visiteurs).
- L'admin se déconnecte seule après 20 min sans activité.

### Sans tunnel (déconseillé)

On peut aussi rendre l'appli joignable directement depuis le réseau
(`http://192.168.1.42:5000/admin`, sans SSH) :

```bash
sudo systemctl edit maleta-occitana
#   ajouter :
#   [Service]
#   Environment=MALETA_HOST=0.0.0.0
sudo systemctl restart maleta-occitana
```

Le code PIN est alors la seule protection, et la connexion n'est pas
chiffrée : à réserver à un réseau privé de confiance (jamais le wifi public
d'un salon), et à retirer après usage (`sudo systemctl revert
maleta-occitana` puis `sudo systemctl restart maleta-occitana`). Ce réglage
survit aux mises à jour par `install.sh`.

## Version démo

Télécharger depuis la page **Releases** du dépôt (pré-release
« demo-latest », mise à jour à chaque modification, ou une version
numérotée) :

- **Windows 10/11** : `MaletaOccitana-Demo.exe` — double-cliquer, rien à
  installer. (Windows SmartScreen peut avertir d'un éditeur inconnu :
  « Informations complémentaires » > « Exécuter quand même ».)
- **Debian 12+ / Ubuntu 22.04+** : `maleta-occitana-demo_<version>_all.deb`
  ```bash
  sudo apt install ./maleta-occitana-demo_*_all.deb
  maleta-occitana-demo        # ou « La Maleta Occitana (démo) » dans le menu
  ```

Différences avec la borne :

- **Une simple fenêtre** (plein écran avec F11, menu « Maleta » pour
  l'administration, l'export et le dossier des données).
- **Entièrement au clavier et à la souris, aucune manette à configurer** :
  chaque action a une touche par défaut.

  | Touche | Action |
  |---|---|
  | Flèches | se déplacer (menu, cartes Memòria) |
  | Entrée | valider / retourner une carte |
  | Échap | retour au menu |
  | 1 / 2 / 3 | réponses (Ven de l'occitan ?, Quiz) |
  | P | Tròba l'objècte : passer l'objet |
  | S / D | Duèl, joueur 1 : réponse A / B |
  | K / L | Duèl, joueur 2 : réponse A / B |
  | F2 | poser un objet (NFC simulé) |
  | F11 | plein écran |
  | Ctrl+Alt+A | administration |

  À la souris : clic sur une tuile, une carte ou une réponse pour la
  choisir ; clic sur un écran sans choix (accueil, diaporama, fin de partie)
  pour continuer ; **clic droit = retour au menu** ; au Duèl, le 1er clic
  répond pour le joueur 1, le 2e pour le joueur 2. Touches modifiables dans
  Configuration (bouton « Remettre les touches par défaut de la démo »).
- **Pas de lecteur NFC** : le bouton « NFC · F2 » en bas à gauche du kiosque
  ouvre la liste des objets ; cliquer sur un objet (ou flèches + Entrée)
  revient à le poser sur le lecteur (Descobèrta, Tròba l'objècte).
- Administration : Ctrl+Alt+A ou l'icône engrenage, **code 1234** (rappelé
  sur l'écran de connexion tant qu'il n'est pas changé).
- Les données (base + médias) sont rangées dans le dossier utilisateur :
  `%APPDATA%\MaletaOccitanaDemo` sous Windows,
  `~/.local/share/maleta-occitana-demo` sous Linux. Désinstaller ou mettre à
  jour la démo ne les efface pas.

## Récupérer le contenu saisi pour la borne (export / import)

Tout ce qui a été saisi à la main — objets (avec images et sons), mots de
« Ven de l'occitan ? », questions du Duèl et du Quiz, vilatges, photos et
vidéos du diaporama, textes et apparence de la borne — s'extrait en un seul
fichier :

1. Dans la démo : **Admin > Exportar / Importar > Telecargar l'export** →
   un fichier `maleta-demo-contenu-AAAAMMJJ-HHMM.zip`.
2. Sur la borne (version standard 1.22, voir ci-dessus) : **Admin > Exportar /
   Importar > Importar**, choisir ce .zip tel quel. Borne restée en v1.11 :
   voir [`docs/import-contenu-version-prod.md`](docs/import-contenu-version-prod.md)
   (2 fichiers à ajouter pour un import en ligne de commande, ou un patch
   pour la page d'admin).
   - « Ajouter » garde le contenu déjà présent et ignore les doublons ;
     « Remplacer » efface d'abord les sections cochées présentes dans le ou
     les fichiers, après une sauvegarde automatique.
   - Les objets venant de la démo n'ont pas de tag NFC : les associer depuis
     la fiche de chaque objet (« Associer un nouveau tag »).

Le .zip contient aussi un dossier `tableur/` : le même contenu en fichiers
CSV, lisibles dans Excel / LibreOffice, modifiables puis réimportables seuls.
Ne sont jamais exportés : le code PIN, les réglages manette/clavier
(propres à chaque machine) et les tags NFC simulés de la démo.

### Écrire les questions dans un tableur (CSV)

Les questions (Quiz, Duèl), les mots de « Ven de l'occitan ? », les
vilatges et les objets peuvent s'écrire **directement dans Excel ou
LibreOffice, sans l'appli**, puis s'importer (démo ou borne, Admin >
Exportar / Importar > Importar, un ou plusieurs .csv d'un coup). Seuls les
images et les sons des objets s'ajoutent ensuite par l'appli.
Sur la borne, le plus simple est de faire l'import depuis un PC, via le
[tunnel SSH](#administrer-la-borne-depuis-un-autre-pc-tunnel-ssh).

- Modèles (une ligne d'en-têtes par fichier + notice) :
  [`docs/modeles-csv/`](docs/modeles-csv/), ou le lien « modèles CSV » de la
  page d'import.
- Exemple, `quiz_questions.csv` :
  ```
  question;reponse_a;reponse_b;reponse_c;bonne_reponse;explication;source;actif;ordre
  …;…;…;…;B;…;IEO;oui;
  ```
- Point-virgule ou virgule, UTF-8 ou encodage Excel : reconnus. Les lignes
  incomplètes sont ignorées et signalées avec leur numéro.
- Détail des colonnes et des règles :
  [guide, section 5](docs/import-contenu-version-prod.md#5-écrire-le-contenu-en-csv-sans-lappli).

L'export marche aussi dans l'autre sens (borne → démo), et sert de
sauvegarde du contenu de la borne.

## Développement

```bash
pip install -r desktop/requirements.txt
python desktop/maleta_desktop.py          # démo dans une fenêtre
python -m pytest tests                     # tests
```

Construire les paquets à la main :

```bash
bash packaging/build_prod_zip.sh                    # -> dist/maleta-occitana-v*.zip (borne)
bash packaging/build_deb.sh                         # -> dist/*.deb (sous Linux)
pyinstaller --noconfirm packaging/maleta-demo.spec  # -> dist/MaletaOccitana-Demo.exe (sous Windows)
```

Sous Linux, la fenêtre utilise WebKitGTK (`python3-gi`,
`gir1.2-webkit2-4.1`, installés automatiquement avec le `.deb`) ; sans
eux, la démo s'ouvre dans le navigateur par défaut.

# Cahier des charges : La Maleta en linha (version web)

Remplace la [proposition](proposition-version-en-ligne.md) du 15/12/2026 après
les décisions de Fabien. Rien n'est encore développé. À valider avant de commencer.

**Maquettes** : `docs/maquettes/web/` (§14). **Vérification complète** de ce
que contient la borne : §13.

## 1. Objectif

Un site public, ouvert à **tout le monde**, où l'on joue aux jeux de la Maleta
dans un navigateur, **au clavier et à la souris uniquement**. Hébergé sur le
VPS de Fabien. Le contenu se gère dans une **administration séparée**, à une
adresse à part, avec identifiants.

La borne (version standard, avec arcade) et la démo **ne changent pas** : la
version web ne doit jamais modifier leur fonctionnement ni leurs mises à jour,
et inversement (voir §7).

## 2. Ce que contient la version web

### Jeux gardés

| Jeu | Remarque |
|---|---|
| Ven de l'occitan ? | tel quel |
| Memòria | tel quel (paires français ↔ occitan, objets de l'admin) |
| Memòria vilatge | tel quel |
| Quiz (1 ou 2 joueurs) | 2 joueurs : sur le même clavier |
| Duèl Occitan (Quiz à 2) | 2 joueurs sur le même clavier, 2 réponses chacun (touches fixes, voir §4) |
| Calandreta golut | tel quel |
| Qué ausisses ? | tel quel |
| Ont es ? (carte) | tel quel, logos des partenaires visibles |
| Escota occitan | gardé ; seuls les fichiers cochés **« Publicar en linha »** sont proposés (§6) |
| Recòrds | **7 jours glissants** (voir §5) |

### Retiré

| Retiré | Ce qui le remplace |
|---|---|
| Lecteur NFC, association des tags | rien |
| **Tròba l'objècte** et **Descobèrta / Pausar un objècte** | retirés du menu |
| Manette (USB et navigateur), réglage manette / clavier | touches fixes (§4) |
| Cadre fotó & vidèo (diaporama) et écran de veille | rien |
| Icône Admin et raccourci Ctrl+Alt+A sur l'écran de jeu | admin à une adresse séparée (§6) |
| Centre de jòcs (ROM, émulateur), compétition aprene | rien |
| Son PipeWire, Wi-Fi, éteindre / redémarrer, mise à jour en un clic | rien (le serveur se met à jour par script, §7) |
| Événements (thème et recòrds par événement) | **retirés** (décision du 15/12) |
| Page de test `/dev/panel`, `/dev/simulate_tag`, `/demo/objects`, `/demo/place` | retirées (pas de porte de test en public) |
| Écran de veille « La maleta escota » | retiré |

Un objet garde ses champs (dont le tag NFC) en base : la version web les ignore.
Ainsi un export de la borne s'importe tel quel sur le site, et inversement.

## 3. Une partie par visiteur

Aujourd'hui une seule partie existe sur le serveur et s'affiche sur tous les
navigateurs ouverts (normal pour la borne, un seul écran). En ligne, chaque
visiteur doit avoir **sa propre partie**.

- Chaque navigateur reçoit un identifiant de partie (cookie de session technique).
- Le serveur garde une partie par identifiant ; l'écran mis à jour n'est envoyé
  **qu'à ce navigateur** (une « room » Socket.IO).
- Deux onglets du même navigateur = la même partie (choix simple ; à défaut,
  un identifiant par onglet).
- Une partie sans activité pendant **15 minutes** est fermée (minuteurs arrêtés,
  mémoire libérée). Revenir sur le site recommence au menu.
- **Plafond** : 200 parties en même temps (réglable). Au-delà, un message
  « Tròp de monde, torna lèu ! » s'affiche.
- **Côté borne** : elle garde une seule partie, partagée comme aujourd'hui. Le
  code des jeux reste commun ; seule la façon d'envoyer l'écran change, avec des
  tests qui vérifient que la borne se comporte exactement comme avant.

## 4. Écran et commandes

- **Bouton « Començar »** à l'arrivée (les navigateurs bloquent le son avant un
  premier clic). Il rappelle les touches.
- **Écran 16/9** de la borne, mis à l'échelle de la fenêtre (bandes sur les
  côtés si besoin). Fonctionne aussi sur tablette et téléphone **en touchant
  l'écran** comme à la souris.
- **Téléphone (0.2.0, `docs/proposition-mobile.md`)** : plein écran au
  « Començar », jeu sur tout l'écran, mise en page compacte en paysage et
  portrait pour les jeux qui s'y prêtent (« Vira lo telefòn » pour les autres),
  bouton « ← », aides clavier masquées, initiales au clavier du téléphone,
  vibrations, « Ajouter à l'écran d'accueil » (PWA).
- **Anar mai luènh (0.3.0, `docs/proposition-anar-mai-luenh.md`)** : tuile de
  ressources sur l'occitan (sites, médias, jeux...) classées par thème, fiche
  en occitan et en français, bouton « Dobrir lo site » + QR code ; vues et
  liens ouverts comptés. Gérées dans /gestion › Anar mai luènh.
- **Reprise de la borne v1.98 (0.3.3)** : tableau de bord « Santat del site »
  (sans lecteur NFC, code PIN, diaporama ni mise à jour de la borne) avec bouton
  de sauvegarde ; golut : un score n'est refusé aux recòrds que s'il est
  impossible au vu du nombre de bons objets ; Escota : pas de limite de 10 s au
  chargement (connexions lentes).
- **Ont es ? (borne v1.99, site 0.3.4)** : 1er clic ou toucher = nom du lieu,
  2e (ou « Aquí ! ») = valider ; sur téléphone, pictos et bouton plus grands.
- **Souris** : clic sur une tuile, une carte, une réponse, un picto = la choisir
  (repris de la démo : `kiosk-demo.js` et la route `/demo/pointer`, **gardée**
  et renommée `/pointer`, sans le panneau « Pausar un objècte »). Clic sur un
  écran de fin = continuer. Clic droit = retour au menu.
  Calandreta golut (borne v1.95 à v1.97, site 0.3.1 et 0.3.2 : que le mot occitan) : l'alouette suit la souris, clic = saut,
  roulette vers le bas (ou ↓ / 2) = « s'aparar » ; sur téléphone, toucher l'alouette
  = s'aparar, toucher ailleurs = saut.
- **Clavier, touches fixes** (pas de réglage dans l'admin). Ce sont celles de
  la démo, déjà testées (`seed_demo_key_map`), plus Espace :

| Action | Touche |
|---|---|
| Se déplacer | flèches |
| Valider | Entrée ou Espace |
| Retour / menu | Échap |
| Ven de l'occitan ? : Vertadièr / Fals | 1 / 2 |
| Quiz à 1 joueur : réponses A, B, C | 1, 2, 3 |
| Réécouter (Qué ausisses ?, Ont es ?) | 2 (comme à la démo) |
| Duèl, joueur 1 : réponse 1 / 2 | S / D |
| Duèl, joueur 2 : réponse 1 / 2 | K / L |
| Recòrds : écrire ses initiales | lettres du clavier directement |

  Les noms de touches affichés à l'écran sont en français (« Entrée », « Échap »),
  pas « Enter » / « Escape » comme aujourd'hui. Le Duèl n'a que 2 réponses par
  joueur (le Quiz à 2 garde 1 bonne et 1 mauvaise réponse, voir README v1.41).
- **Boutons son et plein écran** en haut à droite du menu (à la place des
  icônes Cadre fotó et Admin), plus l'icône Recòrds quand ils sont actifs.
- Écran en bas de page : mentions légales, © contributeurs OpenStreetMap,
  licences des polices.

## 5. Recòrds en ligne : 7 jours glissants

- Le tableau d'un jeu montre les meilleurs scores **des 7 derniers jours**. La
  base garde déjà les dates (`records_manager`) et sait déjà filtrer « 7 derniers
  jours » : on l'utilise pour l'affichage.
- Les scores de plus de 7 jours sont **effacés** chaque nuit (réglage de durée de
  conservation existant, fixé à 7 jours).
- Initiales : 3 lettres, avec la **liste de mots interdits** existante, à
  compléter pour un public large.
- Limite anti-triche simple : un score n'est accepté que s'il vient d'une partie
  réellement jouée sur le serveur, et au plus 1 enregistrement toutes les
  10 secondes par visiteur. Le score est calculé par le serveur pour tous les
  jeux **sauf Calandreta golut** : ce jeu tourne dans la page et envoie son
  score à la fin (`/golut/end`), donc un petit malin peut l'inventer. En ligne,
  le serveur vérifie que le score est possible (durée réelle de la partie,
  nombre d'objets tombés au plus) et refuse sinon.
- L'admin peut supprimer un score (existant).
- Recòrds du site et de la borne **séparés** (deux bases différentes).

## 6. Administration séparée

- Sur **`https://maleta.appsdoc.fr/gestion`** (décidé le 15/12). Aucun lien
  depuis le site public ; `/admin` répond « page introuvable ».
- **Identifiant + mot de passe** (au moins 12 caractères), plusieurs comptes
  possibles, créés en ligne de commande sur le serveur
  (`maleta-web compte ajouter <nom>`). Mots de passe stockés chiffrés (hachage).
- **Essais limités** : pause croissante après 5 échecs par adresse IP et par
  identifiant. Déconnexion après 20 min d'inactivité (comme sur la borne).
- HTTPS obligatoire, cookies de session sécurisés (`Secure`, `HttpOnly`,
  `SameSite`), **protection CSRF** sur tous les formulaires (absente
  aujourd'hui : sans risque sur une borne hors réseau, indispensable en ligne).
- Pages gardées : tableau de bord, objets (Memòria, golut, Qué ausisses),
  vilatges, quiz, Ven de l'occitan, Ont es ? (lieux, carte, OSM), Escota (si
  gardé), recòrds, statistiques, apparence (modèle Senhal / Mercat / Nuèch,
  logo), Exportar / Importar.
- Pages retirées : tags NFC, Fotos & vidèos (diaporama), manette / clavier,
  libellés des boutons, Wi-Fi, son, alimentation (« Atudar »), mise à jour,
  centre de jòcs, aprene, événements.
- **Escota** : nouvelle case « Publicar en linha », décochée par défaut
  (maquette 9). Un fichier non coché n'est jamais servi au public, même par son
  adresse directe.
- Taille maximale des fichiers envoyés (`MAX_CONTENT_LENGTH`, absente
  aujourd'hui) : 60 Mo par envoi (réglable : `MALETA_WEB_MAX_UPLOAD_MB`).
- Pages publiques « Qu'es aquò ? » et « Mentions légales » modifiables dans
  /gestion › Pages du site (texte simple : `## titre`, `- liste`, `**gras**`).
- Fond de carte en **SVG** (Ont es ?) : un SVG peut contenir du script. En
  ligne, les fichiers envoyés sont servis avec un en-tête qui les empêche de
  s'exécuter (`Content-Security-Policy: sandbox`), et le site entier avec une
  politique `script-src 'self'`.

## 7. Ne pas gêner la borne : branches, versions, mises à jour

### Constat

Le workflow GitHub (`build-demo.yml`) se lance sur **toutes les branches** et
publie la pré-release `demo-latest`, dont **la borne tire ses mises à jour**
(*Admin > Mesa a jorn*). Il refuse seulement une version plus ancienne. Donc un
push de cette branche avec du code web, au même numéro de version ou plus haut,
**serait proposé aux bornes**.

(Le push de la proposition a d'ailleurs déjà republié `demo-latest` depuis cette
branche : sans effet, le code de l'appli y est identique à la v1.94.)

### Règles

1. **Dès maintenant** : la branche web ne publie jamais `demo-latest`. Fait dans
   ce commit : le job `release` s'arrête pour la branche
   `claude/adoring-einstein-e4tool` et toute branche `web/*`.
2. **Numéro de version séparé** : `WEB_VERSION` (ex. `web-0.1`), distinct de
   `APP_VERSION` (borne, actuellement 1.94). Changer l'un ne change pas l'autre.
3. **Publication séparée** : un workflow à part, `build-web.yml`, construit
   l'archive `maleta-web-<version>.tar.gz` et la publie dans **sa propre
   pré-release `web-latest`**. Il ne touche jamais `demo-latest` ni les tags `v*`.
   Le workflow de la borne ignore les fichiers web, et inversement.
4. **Code** :
   - les jeux restent **communs** (dossier `maleta-occitana/`), le mode web s'active
     par `MALETA_WEB=1` ; sans cette variable, rien ne change pour la borne et la démo ;
   - ce qui n'existe que pour le web va dans un dossier à part, `web/` : point
     d'entrée `run_web.py`, comptes admin, gestion des parties par visiteur,
     scripts du serveur (`web/deploy/`) ;
   - `install.sh` et l'archive de la borne n'embarquent pas `web/`.
5. **Fusion dans `main`** seulement quand tous les tests de la borne passent, plus
   les nouveaux tests web. Tant que ce n'est pas le cas, le travail reste sur
   cette branche, qui reprend régulièrement les nouveautés de `main`.
6. **Données** : la base et les médias du site sont sur le VPS
   (`/var/lib/maleta-web`), jamais mélangés avec ceux d'une borne. Le contenu
   passe de l'un à l'autre uniquement par *Exportar / Importar*, à la main.

### Mise à jour du site

`sudo maleta-web maj` sur le VPS (même principe que `maleta-maj`) : lit la
pre-release `web-latest` (jamais `demo-latest`), vérifie l'empreinte SHA-256 et
le contenu de l'archive, sauvegarde la base et les médias, rejoue son
`install.sh` ; revient à l'ancien code si l'installation ou le démarrage échoue.
Lancé à la main, pas automatiquement : depuis **/gestion › Mesa a jorn**
(boutons « Chercher une mise à jour » et « Installer », suivi en direct et
journal), ou sur le serveur avec `sudo maleta-web maj` (`--verifier` pour
seulement savoir s'il y a une nouvelle version). Une vérification a lieu chaque
nuit ; une pastille signale une nouvelle version dans le menu de /gestion.

Le site lui-même n'a aucun droit root : /gestion dépose seulement le mot
« verifier » ou « installer » dans `/var/lib/maleta-web/maj/demande` ; l'unité
systemd `maleta-web-maj.path` lance alors `maleta-web-maj --demande` (root), qui
écrit l'état et le journal dans `/var/lib/maleta-web-maj` (lisible par le site).

## 8. Serveur (VPS existant)

Adresse : **maleta.appsdoc.fr**, service local sur **127.0.0.1:8005**.

Installation : archive `maleta-web-v<version>.tar.gz` (construite par
`packaging/build_web_archive.sh` ou publiée dans `web-latest`), puis
`sudo bash install.sh` (relançable ; c'est aussi la mise à jour à la main).

- Debian 12+ ou Ubuntu 22.04+, utilisateur système `maleta-web` sans droits root,
  service systemd durci (n'écrit que dans ses données).
- **nginx** : bloc `/etc/nginx/sites-available/maleta.appsdoc.fr` créé s'il
  n'existe pas (jamais remplacé ensuite), websockets sur `/socket.io/`,
  HTTPS par certbot (proposé par `install.sh`). Les autres sites du VPS ne sont
  pas touchés.
- Commande `maleta-web` : `etat`, `journal`, `compte ajouter|liste|supprimer`,
  `redemarrer`, `sauvegarde`, `maj`.
- Réglages : `/etc/default/maleta-web` (port, domaine, plafond de parties...).
- L'appli en **un seul processus** (les parties vivent en mémoire), service
  systemd `maleta-web` qui redémarre tout seul, écoute seulement sur `127.0.0.1`.
- Données : `/var/lib/maleta-web` (base SQLite + médias). Code :
  `/opt/maleta-web`.
- Sauvegarde chaque nuit (base + médias + pages) dans `/var/backups/maleta-web`,
  14 jours gardés ; à copier aussi hors du VPS.
- Purge chaque heure : recòrds > 7 jours ; parties inactives fermées après 15 min.
- Si d'autres sites tournent déjà sur le VPS : la Maleta a son propre bloc nginx
  et son port local, sans toucher aux autres.

## 9. Données personnelles

- Pas de compte joueur, pas d'e-mail, pas d'outil de mesure d'audience extérieur.
- Un seul cookie côté public : celui de la partie (technique, pas de bandeau).
- Stockés : initiales et scores (7 jours), statistiques anonymes (aucune adresse IP).
- Journaux nginx : adresses IP gardées 14 jours au plus (sécurité).
- Page de mentions légales : éditeur (association), hébergeur, contact.

## 10. Tests et recette

- Tests existants de la borne : **tous verts**, sans modification de leurs attentes.
- Nouveaux tests : deux visiteurs en même temps ne voient jamais la partie de
  l'autre ; fermeture après inactivité ; plafond de parties ; jeux retirés
  absents du menu et de leurs routes ; admin inaccessible sans connexion ;
  limite d'essais ; recòrds de plus de 7 jours ni affichés ni gardés ; touches fixes.
- Essai de charge : 100 parties simultanées sur le VPS.
- Recette par Fabien sur un sous-domaine de test avant l'ouverture.

## 11. Étapes

1. Validation de ce cahier des charges (questions ci-dessous).
2. Mode web : menu réduit, retraits, touches fixes, « Començar », mise à
   l'échelle. Testable en local.
3. Une partie par visiteur, avec ses tests.
4. Administration séparée et comptes.
5. Recòrds 7 jours.
6. Workflow `build-web.yml`, scripts `web/deploy/` (installation, nginx,
   systemd, sauvegarde, `maleta-web-maj`), guide d'installation.
7. Mise en ligne sur le sous-domaine de test, recette, ouverture.

## 12. Décisions et questions

Décidé le 15/12 :

- Escota gardé avec la case « Publicar en linha » ; événements retirés.
- Adresse `maleta.appsdoc.fr`, port local 8005, administration sur `/gestion`.
- Touches : celles de la démo.
- « Qu'es aquò ? » : pré-rempli, à relire et modifier dans /gestion.
- Mentions légales : complétées plus tard par Fabien, dans /gestion.
- Le mot de passe de l'administration n'est écrit nulle part dans le dépôt ni
  dans l'archive : il est tapé à l'installation (`install.sh` le demande).

## 13. Vérification : tout ce que contient la borne, et son sort en ligne

Relevé fait dans le code v1.94 (modules, routes, réglages, écrans), pour ne
rien oublier. **En gras** : points qui n'étaient pas encore dans ce cahier.

### Écrans et jeux (`game_controller.py`, `kiosk.html`)

| Élément | En ligne |
|---|---|
| Menu « Tria un jòc », ordre / tuiles cachées / colonnes (Configuracion) | gardé |
| Retour automatique au menu après inactivité (`return_seconds`) | gardé |
| Ven de l'occitan, Memòria (+ choix vilatge, nombre de cartes), Quiz (1 ou 2), Golut, Qué ausisses, Ont es ?, Escota | gardés |
| Tròba l'objècte, Descobèrta, panneau Pausar un objècte | retirés |
| Cadre fotó, diaporama de veille, affiches et partenaires du diaporama | retirés |
| **Écran d'attente « La maleta escota » (NFC)** | retiré |
| Écran de saisie des initiales | gardé, **lettres tapées directement** |
| Recòrds (écran + icône du menu) | gardés, Uèi + 7 darrièrs jorns |
| Bandeau d'événement, thème d'événement | retirés |
| Jeu externe aprene, Centre de jòcs | retirés |
| **Messages de déconnexion** (websocket coupé, serveur redémarré) | à ajouter : « Connexion perdue… » puis retour au menu |

### Routes du navigateur (`blueprints/kiosk.py`)

Toutes celles qui restent doivent retrouver **la partie du visiteur** :
`/records/open`, `/records/letters`, `/golut/end`, `/que_ausisses/select`,
`/carta/select`, `/escota/<what>`, `/demo/pointer` (→ `/pointer`),
`/dev/action/<action>` (→ `/action/<action>`, utilisée par le clavier).
Chacune est **limitée en nombre d'appels** par visiteur (anti-abus).
Retirées : `/dev/panel`, `/dev/simulate_tag`, `/demo/objects`, `/demo/place`,
`/diaporama`, `/externe/*`.

### Administration (`blueprints/admin*.py`)

| Page | En ligne |
|---|---|
| Tableau de bord, Estadísticas (+ export CSV) | gardés ; « sur la borne » → « sur le site » |
| Objèctes, **Etiquetas** (thèmes de Memòria / golut) | gardés, sans la partie tag NFC |
| Ven de l'occitan, Vilatges, Quiz & Duèl, Ont es ? (lieux, carte, types, partenaires, OSM) | gardés |
| Escota (+ rubriques) | gardé + case « Publicar en linha » |
| Mediatèca | gardée (fichiers orphelins, espace disque du VPS) |
| Configuracion : modèle d'interface, logo / croix, **textes de l'écran** | gardés, **sans les textes NFC** |
| Configuracion : **réglages par jeu** (durées, nombre de questions, recòrds actifs) | gardés |
| Configuracion : manette, clavier, **libellés des boutons**, diaporama, son, Wi-Fi | retirés |
| Recòrds (recherche, suppression, mots interdits, durée gardée) | gardés, durée fixée à 7 jours |
| Exportar / Importar, modèles CSV | gardés (voir ci-dessous) |
| Fotos & vidèos, Eveniments, Mesa a jorn, Jòcs amagats, Atudar | retirés |
| Connexion par PIN, « Tornar al quiòsc » | remplacés par identifiant + mot de passe |

### Import / export entre la borne et le site

- **Borne → site** : les sections sans objet en ligne (Fotos & vidèos,
  événements, tags NFC, réglages manette) sont **ignorées** avec un message, pas
  importées.
- **Site → borne** : l'export du site porte `"source": "web"`. Importé sur une
  borne en mode « Ajouter », il ne touche **ni** son diaporama, **ni** ses
  événements, **ni** ses tags, **ni** sa manette. Le champ « Publicar en linha »
  est ignoré par la borne ; à vérifier par un test sur une borne en v1.94.
- Le format reste `maleta-occitana-contenu` version 1 (pas de changement cassant).

### Modules sans objet en ligne (jamais chargés en mode web)

`tag_reader`, `input_bus` (pygame), `sound_manager` (PipeWire), `wifi_manager`,
`power_manager`, `update_manager`, `browser_driver`, `hidden_games`,
`rom_manager`, `cover_lookup` ; `static/vendor/emulatorjs` (9,6 Mo) n'est pas
dans l'archive web.

### Statistiques (`stats_manager.py`)

Aujourd'hui elles observent **l'unique** partie de la borne. En ligne : un seul
enregistreur pour toutes les parties ; une « visite » = une partie de visiteur.
Aucune adresse IP enregistrée.

### Navigateurs et appareils

- Chrome, Edge, Firefox, Safari (2 dernières versions), sur ordinateur,
  tablette et téléphone (paysage conseillé, maquette 5).
- **Son sur iPhone / iPad** : Safari bloque le son plus durement ; le bouton
  « Començar » sert aussi à le débloquer. À essayer sur un vrai appareil.
- Fuseau horaire du serveur : Europe/Paris (pour « Uèi » et les 7 jours).

### Le site lui-même

- Titre, description et image de partage (pour les liens envoyés sur les
  réseaux sociaux), icône d'onglet.
- `robots.txt` : jeu indexé, admin jamais.
- Pages : « Qu'es aquò ? », « Mentions légales », page « introuvable ».
- Journaux tournants (logrotate), alerte si le disque se remplit, vérification
  simple que le site répond (une fois par heure).

## 14. Maquettes

Dans `docs/maquettes/web/`. Ce sont les **vraies pages** de la Maleta v1.94
(mode démo, contenu de test), modifiées à l'écran pour montrer la version
web ; en pointillés rouges : ce qui est nouveau. Source : `src/` (`web.js`
contient toutes les modifications ; `shot.js` refait les images).

| Fichier | Ce qu'il montre |
|---|---|
| `1-arrivada-comencar.png` | Arrivée sur le site : bouton « Començar » (débloque le son), rappel des touches |
| `2-menu-fenestra-larga.png` | Menu web dans une fenêtre large : 7 jeux, plus d'icône Admin ni Cadre fotó, boutons son et plein écran, bandeau clavier / souris à la place du bandeau NFC, bandes noires sur les côtés, pied de page |
| `3-duel-clavier.png` | Duèl à 2 sur le même clavier (S D / K L) |
| `4-records-7-jorns.png` | Recòrds : Uèi + Los 7 darrièrs jorns |
| `5-telefon.png` | Téléphone en paysage (jeu plein écran) et en portrait (message « Vira lo telefòn », jeu toujours jouable) |
| `6-trop-de-monde.png` | Plafond de parties atteint |
| `7-gestion-connexion.png` | Admin à son adresse séparée : identifiant + mot de passe |
| `8-gestion-tableau-de-bord.png` | Tableau de bord : menu réduit, badge EN LINHA, plus de Tròba l'objècte ni de Cadre fotó |
| `9-gestion-escota-publicar.png` | Escota : case « Publicar en linha » |

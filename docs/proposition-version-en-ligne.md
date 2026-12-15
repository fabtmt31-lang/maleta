# Proposition : « La Maleta en linha » — version jouable en ligne, sur un VPS

> **Remplacée par le [cahier des charges de la version web](cahier-des-charges-web.md)** (décisions du 15/12/2026).

Proposition avant développement : rien n'est codé ici. Il s'agit de rendre les
jeux de la Maleta jouables depuis n'importe quel navigateur (ordinateur,
tablette, téléphone), sur un site hébergé sur un petit serveur loué (VPS),
**sans lecteur NFC, sans manette USB, sans rien du matériel de la borne**.

## Le principe retenu : le même code, un mode « web »

Pas de copie séparée du projet : la borne continue d'évoluer, et une copie
prendrait vite du retard. On ajoute un troisième mode à côté de la borne et de
la démo, activé par `MALETA_WEB=1`, comme `MALETA_DEMO=1` aujourd'hui.

| | Borne | Démo (PC) | **En ligne (nouveau)** |
|---|---|---|---|
| Où | petit PC Debian du stand | fenêtre sur un PC | site web sur un VPS |
| Joueurs | 1 écran, joué par tous | 1 écran | **1 partie par visiteur** |
| Objets | lecteur NFC | panneau « Pausar un objècte » | panneau « Pausar un objècte » |
| Commandes | manette USB + clavier | clavier + souris | clavier, souris, **tactile**, manette du navigateur |
| Admin | PIN, en local | PIN | **mot de passe, HTTPS, essais limités** |

La démo a déjà fait la moitié du travail : elle remplace le lecteur NFC par un
panneau d'objets à cliquer (`kiosk-demo.js`, routes `/demo/place` et
`/demo/pointer`) et se joue au clavier et à la souris. Le mode web part de là.

## Le vrai chantier : une partie par visiteur

Aujourd'hui, **toute la partie se déroule sur le serveur**, dans un seul
`GameController` (3 500 lignes) : il garde l'état (menu, quiz, carte…), lance
les minuteurs et envoie l'écran à jour à *tous* les navigateurs ouverts. C'est
voulu pour la borne (un seul écran). En ligne, deux visiteurs piloteraient
**la même partie** : le premier qui appuie sur une flèche bouge le menu de
l'autre.

Deux façons de corriger :

1. **Un `GameController` par visiteur** *(recommandé)*. Chaque navigateur reçoit
   un identifiant de partie (cookie de session) ; le serveur garde une partie
   par identifiant, et n'envoie l'écran qu'à ce visiteur (une « room »
   Socket.IO au lieu de l'envoi à tous). Les routes appelées par le navigateur
   (`/carta/select`, `/records/letters`, `/dev/action/…`) retrouvent la partie
   du visiteur par ce cookie. Les jeux eux-mêmes ne changent presque pas : la
   modification se concentre dans l'envoi de l'écran (`_broadcast_state` et
   les 6 autres `socketio.emit`) et dans `app.py`.
   - Une partie inactive est fermée au bout de 15 min (minuteurs arrêtés,
     mémoire libérée).
   - Un plafond de parties simultanées (ex. 100) protège le serveur ; au-delà,
     un message « Torna lèu ! » s'affiche.
2. Réécrire les jeux en JavaScript, entièrement dans le navigateur.
   Plus léger pour le serveur, mais c'est refaire 3 500 lignes de règles déjà
   testées, puis maintenir deux versions de chaque jeu. **Écarté.**

Pour quelques dizaines de joueurs en même temps (une classe, un événement),
l'option 1 tient sans problème sur un petit VPS.

## Ce qui est retiré ou remplacé en ligne

| Fonction de la borne | En ligne |
|---|---|
| **Lecteur NFC** (`tag_reader.py`, association des tags dans l'admin, `/dev/panel`, `/dev/simulate_tag`) | **Retiré.** Descobèrta et Tròba l'objècte se jouent avec le panneau « Pausar un objècte » de la démo, agrandi et adapté au tactile. Les fiches objets gardent leur tag, simplement ignoré. |
| **Manette USB** (`input_bus.py`, pygame côté serveur) | **Retirée.** Clavier + souris + toucher. En option : manette branchée sur l'ordinateur du joueur, lue par le navigateur (Gamepad API). |
| **Son PipeWire, casque USB** (`sound_manager.py`) | Retiré : le son sort du navigateur. |
| **Wi-Fi, éteindre / redémarrer** (`wifi_manager.py`, `power_manager.py`) | Retirés de l'admin. |
| **Mise à jour en un clic** (`maleta-maj`) | Retirée : le serveur se met à jour par un script de déploiement. |
| **Centre de jòcs** (ROM + émulateur) | **Retiré.** Diffuser des ROM au public sur internet n'est pas permis ; sur la borne, l'école reste dans un cadre privé, pas en ligne. |
| **Compétition aprene** (`browser_driver.py`, pilotage de Chromium) | Remplacée par un simple lien qui ouvre aprene dans un nouvel onglet (chacun avec son compte). |
| **Écran de veille** | Retiré (inutile sur un site). Le Cadre fotó reste accessible depuis le menu, avec les seules photos autorisées (voir plus bas). |
| **Statistiques** | Gardées, en comptant les parties de tous les visiteurs. |
| **Recòrds** | Gardés, **séparés de ceux de la borne** ; initiales limitées à 3 lettres, avec une liste de mots interdits. |

Tout passe par des interrupteurs dans `config.py` (`WEB_MODE`, et une liste des
fonctions coupées), pour ne pas casser la borne ni la démo.

## Adapter l'écran au web

- **Bouton « Començar »** au premier affichage : les navigateurs bloquent le son
  tant que le visiteur n'a pas cliqué ou touché l'écran.
- **Tous les formats d'écran** : l'écran de la borne est pensé en 16/9
  (1280×720, 1920×1080). On garde ce cadre et on l'agrandit ou le réduit pour
  remplir la fenêtre (bandes sur les côtés si besoin). Le jeu ne change pas de
  mise en page.
- **Téléphone et tablette** : une croix + boutons à l'écran, affichés seulement
  sur un écran tactile, envoient les mêmes actions que le clavier.
- **Duèl Occitan** (2 joueurs) : à deux sur le même clavier ou la même
  tablette (deux zones de boutons). Pas de jeu à distance dans un premier temps.
- Mentions en bas de page : OpenStreetMap (déjà sur la carte), mentions
  légales, licences des polices.

## Admin et sécurité

Un PIN de 4 chiffres suffit sur un stand, pas sur internet. En ligne :

- **HTTPS obligatoire** (certificat Let's Encrypt gratuit).
- **Mot de passe** d'au moins 12 caractères à la place du PIN, et
  **essais limités** (pause croissante après 5 échecs par adresse).
- En plus, au choix : l'admin n'est ouverte qu'à certaines adresses, ou
  protégée par un second mot de passe au niveau du serveur web (nginx).
- Taille des fichiers envoyés limitée (images, sons, vidéos).
- Le serveur ne tourne pas en administrateur (utilisateur `maleta`, comme sur la borne).

**Option plus simple à envisager** : pas d'admin du tout sur le site. Le
contenu se prépare sur la borne ou dans la démo, puis on envoie l'export
(*Admin > Exportar*, déjà existant) sur le serveur. Moins de risques, mais
chaque correction passe par un export.

## Contenu, droits et RGPD

C'est le point à trancher avec l'équipe de la Calandreta avant toute mise en
ligne :

- **Photos et vidéos d'enfants** (Cadre fotó) : un stand n'est pas internet.
  Ajouter une case **« Publicar en linha »** sur chaque photo, vidéo et son,
  **décochée par défaut** : rien ne part en ligne sans qu'on l'ait choisi, et
  seulement avec les autorisations des familles.
- **Chansons, contes, vidéos d'Escota** : diffuser en ligne une œuvre protégée
  demande l'accord des auteurs (ou de la SACEM). Même case « Publicar en linha ».
- **Logos des partenaires** (Ont es ?) : les prévenir qu'ils seront visibles sur le site.
- **Joueurs** : aucun compte, aucune adresse e-mail, aucun outil de mesure
  d'audience extérieur. Le seul cookie est celui de la partie (technique, sans
  bandeau de consentement). Hébergement en France / UE.

## Le serveur (VPS)

- **Machine** : un VPS Debian 12, 2 cœurs, 2 à 4 Go de mémoire, 40 Go de
  disque, hébergé en France (OVH, Scaleway, o2switch, Infomaniak…) :
  environ **5 à 10 € par mois**. Plus un nom de domaine (≈ 10 € par an).
- **Organisation** :
  - nginx devant : HTTPS, websockets, et envoi direct des fichiers médias et
    statiques (rapide, mis en cache) ;
  - l'appli Flask-SocketIO derrière, en **un seul processus** (les parties
    vivent en mémoire ; plusieurs processus ne se partageraient pas les
    parties) ;
  - un service systemd `maleta-web` qui redémarre tout seul ;
  - données dans `/var/lib/maleta-web` (base SQLite + médias), séparées du code.
- **Sauvegardes** : chaque nuit, copie de la base (`sqlite3 .backup`) et des
  médias, 14 jours gardés, dont une copie hors du serveur.
- **Mise à jour** : `deploy/maj-web.sh` récupère une version publiée sur
  GitHub, sauvegarde, installe, redémarre (même logique que `maleta-maj` sur la borne).
- **Livrables dans le dépôt** : `deploy/` avec `install-vps.sh`, la
  configuration nginx, le service systemd, le script de sauvegarde, et un guide
  pas à pas (louer le VPS → site en ligne).

## Étapes proposées

1. **Décisions** (questions plus bas), puis maquettes de l'écran d'accueil web et
   des commandes tactiles.
2. **Mode web** : interrupteurs, retrait NFC / manette / matériel, panneau
   d'objets, bouton « Començar », écran à l'échelle. Testable en local.
3. **Une partie par visiteur** : le chantier principal, avec des tests à
   plusieurs navigateurs simultanés (un visiteur ne doit jamais voir la partie
   d'un autre).
4. **Admin en ligne** (si retenue) : mot de passe, limites, case « Publicar en linha ».
5. **Serveur** : scripts `deploy/`, mise en ligne sur un sous-domaine de test,
   puis ouverture.
6. Plus tard, si utile : la borne récupère le contenu du site (un seul endroit
   pour saisir), version installable sur téléphone (PWA), Duèl à distance.

## Questions à trancher

1. **Pour qui ?** Les familles et élèves de la Calandreta (lien partagé), ou
   tout public (référencé, annoncé) ? Ça change le niveau de modération des
   recòrds et des médias.
2. **Admin en ligne**, ou contenu préparé sur la borne / la démo puis envoyé par
   export ?
3. **Quels jeux en ligne ?** Proposition : tous sauf le Centre de jòcs. Faut-il
   aussi retirer Tròba l'objècte, qui perd son intérêt sans objets réels ?
4. **Nom de domaine** et hébergeur (si l'association en a déjà un).
5. **Recòrds en ligne** : à garder, ou à retirer pour éviter toute modération ?

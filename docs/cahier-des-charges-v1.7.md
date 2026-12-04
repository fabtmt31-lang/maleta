# v1.7 — Configuracion : Son et Wi-Fi — proposition

Statut : **proposition** (en attente des choix de Fabien). Maquettes dans
[`docs/maquettes/v1.7/`](maquettes/v1.7/) (données fictives).

## 1. Configuracion : deux cartes en plus

Maquette `1-configuracion-cartes.png`. La carte « Autres réglages » compte
deux cartes en plus, qui affichent chacune un résumé de l'état actuel :

- **Son** : sortie en cours, par exemple « 🎧 casque USB » ;
- **Wi-Fi** : « connecté : <réseau> ».

## 2. Page Son (nouveau)

Maquette `2-son.png`.

- **Où sort le son** : la liste des sorties détectées (haut-parleurs ou
  jack, écran HDMI, casque USB).
  - On en choisit une, et un lien « Tester » joue un son sur cette sortie.
  - La sortie en cours est marquée « en cours ».
- **Bascule automatique** : quand on branche le casque, le son passe dessus.
  - Quand on le débranche, le son revient à la sortie choisie.
  - Un petit message s'affiche sur la borne : « 🎧 lo son passa al casc ».
- **Volume général** :
  - le réglage s'applique tout de suite sur la borne ;
  - un **volume maximum autorisé** protège les oreilles ;
  - un bouton **couper le son** met tout en silence.
- **Volume propre au casque**, en option : il est retenu à part, avec son
  propre maximum.
- **Son des vidéos du diaporama** : interrupteur, éteint par défaut. Les
  vidéos restent muettes, comme aujourd'hui.
- Un bouton **« Jouer un son de test »** en haut de la page.

Côté technique :

- `install.sh` installe **PipeWire** (`pipewire`, `pipewire-pulse`,
  `wireplumber`), le gestionnaire de son standard de Linux. Il détecte les
  sorties branchées à chaud.
- Un nouveau `managers/sound_manager.py` pilote le son avec `wpctl`.
- Une borne déjà installée reçoit PipeWire par **Mesa a jorn** ou en
  relançant `install.sh`. En attendant, la page le signale et le son reste
  sur la sortie par défaut.
- Sur la **démo Windows**, la page est masquée : Windows gère déjà les
  sorties.

## 3. Wi-Fi rangé dans Configuracion

Maquette `3-wifi-dans-configuracion.png`. C'est la même page qu'aujourd'hui,
avec trois changements :

- le fil d'Ariane devient « Configuracion » ;
- le menu de gauche allume « Configuracion », au lieu de rien ;
- Jòcs amagats, la bibliothèque et la mise à jour gardent un lien « Wi-Fi »
  qui mène ici.

## 4. Questions à trancher

1. **Sorties** : haut-parleurs, HDMI et casque USB. Faut-il prévoir le
   **Bluetooth** plus tard, ou pas du tout ?
2. **Bascule automatique** sur le casque : activée par défaut ?
3. **Volume maximum** : faut-il le garder, et avec quelle valeur par défaut
   (85 % proposé) ?
4. **Volume séparé** pour le casque : utile, ou un seul volume suffit ?
5. **Son des vidéos** du diaporama : faut-il ajouter l'interrupteur ?
6. **Volume à la manette**, depuis le menu de la borne (par exemple un
   bouton « volume + / − ») : à ajouter ?

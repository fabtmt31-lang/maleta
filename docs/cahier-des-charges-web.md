# Cahier des charges : La Maleta en linha (version web)

Remplace la [proposition](proposition-version-en-ligne.md) du 15/12/2026 après
les décisions de Fabien. Rien n'est encore développé. À valider avant de commencer.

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
| Duèl Occitan | 2 joueurs sur le même clavier (touches fixes, voir §4) |
| Calandreta golut | tel quel |
| Qué ausisses ? | tel quel |
| Ont es ? (carte) | tel quel, logos des partenaires visibles |
| Escota occitan | **à confirmer** (question 1, droits d'auteur) |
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
| Événements (thème et recòrds par événement) | **à confirmer** (question 2) |
| Page de test `/dev/panel`, routes `/dev/…` et `/demo/…` | retirées (pas de porte de test en public) |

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
  l'écran** comme à la souris, sans boutons tactiles en plus.
- **Souris** : clic sur une tuile, une carte, une réponse, un picto = la choisir
  (repris de la démo). Clic sur un écran de fin = continuer.
- **Clavier, touches fixes** (pas de réglage dans l'admin) :

| Action | Touche |
|---|---|
| Se déplacer | flèches |
| Valider | Entrée ou Espace |
| Retour / menu | Échap |
| Réécouter (Qué ausisses ?, Ont es ?) | R |
| Quiz / Duèl, joueur 1 : réponses A, B, C | A, Z, E |
| Quiz / Duèl, joueur 2 : réponses A, B, C | I, O, P |

  (disposition AZERTY ; les touches sont à valider en essayant.)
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
  réellement jouée sur le serveur (c'est déjà le cas : le score est calculé par
  le serveur, pas par le navigateur), et au plus 1 enregistrement toutes les
  10 secondes par visiteur.
- L'admin peut supprimer un score (existant).
- Recòrds du site et de la borne **séparés** (deux bases différentes).

## 6. Administration séparée

- À une **adresse distincte** du jeu : sous-domaine (ex. `gestion.domaine.fr`)
  *ou* chemin non annoncé (`/gestion`). Aucun lien depuis le site public.
- **Identifiant + mot de passe** (au moins 12 caractères), plusieurs comptes
  possibles, créés en ligne de commande sur le serveur
  (`maleta-web compte ajouter <nom>`). Mots de passe stockés chiffrés (hachage).
- **Essais limités** : pause croissante après 5 échecs par adresse IP et par
  identifiant. Déconnexion après 2 h d'inactivité.
- HTTPS obligatoire, cookies de session sécurisés, protection CSRF sur les formulaires.
- Pages gardées : tableau de bord, objets (Memòria, golut, Qué ausisses),
  vilatges, quiz, Ven de l'occitan, Ont es ? (lieux, carte, OSM), Escota (si
  gardé), recòrds, statistiques, apparence (modèle Senhal / Mercat / Nuèch,
  logo), Exportar / Importar.
- Pages retirées : tags NFC, diaporama, manette / clavier, Wi-Fi, son,
  alimentation, mise à jour, centre de jòcs, aprene, événements (si retirés).
- Taille maximale des fichiers envoyés (ex. 20 Mo, à préciser).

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

Script `maleta-web-maj` sur le VPS (même principe que `maleta-maj`) : télécharge
la dernière `web-latest`, vérifie l'empreinte SHA-256, sauvegarde la base et les
médias, installe, redémarre ; revient à l'ancienne version si le démarrage
échoue. Lancé à la main (`sudo maleta-web-maj`), pas automatiquement.

## 8. Serveur (VPS existant)

À compléter avec les caractéristiques du VPS (question 4).

- Debian 12 (ou Ubuntu 22.04+), utilisateur système `maleta-web` sans droits root.
- **nginx** : HTTPS (Let's Encrypt), websockets, fichiers statiques et médias
  servis directement avec cache. Limite de débit sur la connexion admin.
- L'appli en **un seul processus** (les parties vivent en mémoire), service
  systemd `maleta-web` qui redémarre tout seul, écoute seulement sur `127.0.0.1`.
- Données : `/var/lib/maleta-web` (base SQLite + médias). Code :
  `/opt/maleta-web`.
- Sauvegarde chaque nuit (base + médias), 14 jours gardés, une copie hors du VPS.
- Purge nuit : recòrds > 7 jours, parties fermées.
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

## 12. Questions restantes

1. **Escota occitan** (chansons, contes, vidéos) : le garder en ligne ? Diffuser
   publiquement une œuvre protégée demande l'accord des auteurs ou de la SACEM.
   Proposition : le garder, avec une case « Publicar en linha » par fichier,
   décochée par défaut.
2. **Événements** : les retirer de la version web ? (proposition : oui, les
   recòrds sur 7 jours les remplacent.)
3. **Adresse** : nom de domaine, et admin en sous-domaine ou en chemin `/gestion` ?
4. **VPS** : système (Debian / Ubuntu, version), mémoire, et y a-t-il déjà
   d'autres sites (nginx, Apache, Docker) ?
5. **Touches** du tableau §4 : conviennent-elles ?

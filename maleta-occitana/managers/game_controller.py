"""Machine a etats du kiosque, cote serveur.

Etape 2 : ajout du menu "Tria un jòc", du jeu chronometre "Tròba l'objècte"
et du mode veille/diaporama "Cadre fotó & vidèo".
Etape 2 bis (14/09/2026) : le MENU devient l'ecran d'accueil par defaut de
la borne (au demarrage, et apres inactivite), avec une icone Admin en plus
des tuiles de jeu. Etats et transitions :

    MENU (ecran d'accueil, etat de demarrage)
    MENU  --(gauche/droite)-->  MENU (change la tuile/icone selectionnee)
    MENU  --(select, tuile de jeu)-->  TROBA / VERTADIER / DUEL / MEMORIA / MEMORIA_VILATGE / QUIZ
    MENU  --(select, icone Cadre fotó)-->  VEILLE (le diaporama EST la veille, voir plus bas -- lancement volontaire ;
                                                     v0.8 : icone a part, plus une tuile de jeu, voir plus bas)
    MENU  --(select, icone Admin)-->  MENU (inchange ; declenche juste une redirection cote client vers /admin, voir plus bas)
    MENU  --(tag scanne, objet trouve)-->  DESCOBERTA

    DESCOBERTA  --(action "back", ou inactivite)-->  MENU
    DESCOBERTA  --(tag scanne, autre objet)-->  DESCOBERTA (nouvel objet)

    VEILLE  --(n'importe quelle action manette)-->  MENU
    VEILLE  --(tag scanne, objet trouve)-->  DESCOBERTA

    TROBA  --(bon tag scanne)-->  TROBA (mot suivant) ou TROBA_FIN (dernier mot)
    TROBA  --(mauvais tag, ou temps ecoule)-->  TROBA (nouvelle tentative / mot suivant)
    TROBA  --(action "back")-->  MENU
    TROBA_FIN  --(n'importe quelle action, ou delai ecoule)-->  MENU

    MENU --(icone « Cadre fotó »)-->  VEILLE (lancement volontaire du diaporama/ecran vitrine ;
          v1.31 : plus de bouton de manette dedie, l'ancienne action "start_idle" est retiree)

    v0.7 (15/09/2026) -- jeu a 2 joueurs "Duèl Occitan" (voir plus bas pour
    le detail) :
    DUEL  --(les 2 joueurs ont repondu, ou temps ecoule)-->  DUEL (question suivante) ou DUEL_FIN (derniere question)
    DUEL  --(action "back")-->  MENU
    DUEL_FIN  --(n'importe quelle action, ou delai ecoule)-->  MENU

    v0.72 (15/09/2026) -- jeu "Memòria" (piste bonus, voir plus bas) :
    MEMORIA  --(2e carte retournee, meme paire)-->  MEMORIA (paire figee) ou MEMORIA_FIN (derniere paire)
    MEMORIA  --(2e carte retournee, paire differente)-->  MEMORIA (les 2 cartes se referment)
    MEMORIA  --(action "back")-->  MENU
    MEMORIA_FIN  --(n'importe quelle action, ou delai ecoule)-->  MENU

    v0.8 -- "Memòria vilatge" (nouvelle activite, meme mecanique generique
    que Memòria -- voir MEMORIA_VARIANTS plus bas) :
    MEMORIA_VILATGE  --(memes transitions que MEMORIA ci-dessus)-->  MEMORIA_VILATGE / MEMORIA_VILATGE_FIN
    MEMORIA_VILATGE  --(action "back")-->  MENU
    MEMORIA_VILATGE_FIN  --(n'importe quelle action, ou delai ecoule)-->  MENU

    v0.8 -- "Quiz Calandreta" (nouvelle activite, 3e piste envisagee depuis le
    13/09/2026 -- voir concept-borne-interactive.md) : meme structure que
    Ven de l'occitan (ex-« Ven de l'occitan ») (1 joueur, retour + explication puis question
    suivante) mais a 3 reponses possibles (A/B/C) au lieu d'un vrai/faux :
    QUIZ  --(reponse donnee, ou temps ecoule)-->  QUIZ (question suivante) ou QUIZ_FIN (derniere question)
    QUIZ  --(action "back")-->  MENU
    QUIZ_FIN  --(n'importe quelle action, ou delai ecoule)-->  MENU

Le lecteur NFC reste dedie au mode "objets" (concept-borne-interactive.md) :
poser un objet ouvre toujours DESCOBERTA depuis le MENU ou la VEILLE, sauf
pendant une manche de TROBA ou poser un objet sert a repondre a la question
en cours plutot qu'a parcourir librement.

Choix de conception a noter (pas de round-trip de confirmation avant de
coder, mais documente ici pour etre facilement ajuste si besoin) :

- Le MENU ("Tria un jòc") est desormais l'ecran d'accueil par defaut de la
  borne : demarrage du service, retour apres inactivite depuis DESCOBERTA
  ou une manche de TROBA, retour depuis l'ecran de fin de TROBA. La VEILLE
  (diaporama/ecran vitrine) n'est plus atteinte automatiquement par
  inactivite -- seulement de facon volontaire (bouton Start, ou tuile
  "Cadre fotó" du menu). Consequence acceptee : sans personne devant la
  borne, l'ecran reste sur le menu plutot que de relancer le diaporama
  tout seul -- Fabien a confirme prefer cette simplicite (14/09/2026).
- VEILLE ne distingue pas "diaporama" de l'ancien ecran "Pausa un objècte" :
  le serveur envoie toujours l'etat "veille" + la liste des medias actifs ;
  c'est le CLIENT (kiosk.js) qui affiche le diaporama si la liste n'est pas
  vide, sinon le message d'accueil "Pausa un objècte" (cas d'une borne toute
  neuve, avant que l'admin n'ait ajoute la moindre photo). Un seul etat
  serveur, deux rendus cote client selon le contenu disponible.
- Icone Admin (14/09/2026) : ce n'est pas une "activite" au sens des jeux --
  elle n'a pas de tuile dans MENU_ACTIVITIES et ne fait jamais changer
  self.state. C'est un slot de navigation virtuel supplementaire, navigable
  comme les tuiles a gauche/droite. La selectionner emet un evenement
  websocket ponctuel "open_admin" (namespace /kiosk) ; c'est kiosk.js qui
  redirige le navigateur vers /admin, exactement comme le raccourci clavier
  Ctrl+Alt+A deja en place -- les deux moyens d'acceder a l'admin coexistent,
  l'icone n'a pas remplace le raccourci (demande explicite de Fabien).
- v0.8 : icone "Cadre fotó" (demande de Fabien : "passer l'appli cadre photo
  avec une petite icone sous la roue cranté comme ça seul les jeux restent en
  grand") -- le diaporama n'est plus une tuile de MENU_ACTIVITIES (il ne
  s'agit pas d'un "jeu" a proprement parler), c'est desormais une seconde
  icone virtuelle a cote de l'icone Admin, meme principe de slot de
  navigation. Il y a donc maintenant DEUX slots virtuels apres les tuiles de
  jeu : index == len(MENU_ACTIVITIES) pour "Cadre fotó" (bascule directement
  sur VEILLE, equivalent a l'ancienne tuile), index == len(MENU_ACTIVITIES) + 1
  pour Admin (inchange). Voir _move_menu_selection/_select_menu_activity.
- Une reponse fausse pendant TROBA relance un minuteur complet pour le meme
  mot (pas le temps restant exact) -- simplification deliberee, largement
  suffisante pour l'usage vise (quelques secondes de generosite en plus
  apres une erreur n'est pas genant sur un stand).
- v0.72 : Memòria (jeu "associer deux cartes qui vont ensemble", tranche par
  Fabien le 15/09/2026) est 100% a l'ecran/manette, SANS les objets physiques
  (le lecteur NFC ne peut scanner qu'un seul objet a la fois -- incompatible
  avec un vrai memory a 2 cartes retournees). Navigation cote manette :
  uniquement "left"/"right" (curseur dans une liste a plat de cartes, ordre
  de lecture) + "select" (retourner la carte sous le curseur) + "back" --
  delibere pour ne demander AUCUNE nouvelle action manette configurable
  (contrairement au Duèl Occitan, qui avait demande 4 boutons a assigner
  manuellement) : le jeu est jouable immediatement, sans aucune configuration
  prealable.
  v0.8 (evolution demandee par Fabien) : chaque paire de cartes montre
  desormais le mot FRANCAIS d'un cote et le mot OCCITAN de l'autre (plus une
  image + un mot -- "plus pertinent" pour vraiment apprendre la traduction).
  DEUX variantes de contenu partagent cette meme mecanique generique (voir
  MEMORIA_VARIANTS ci-dessous et start_memoria) : "memoria" reutilise les
  objets deja actifs (object_manager.list_objects, name_fr/name_oc deja
  obligatoires -- aucun nouveau contenu a saisir) ; "memoria_vilatge"
  (nouvelle activite) reutilise la nouvelle table `villages` (noms de
  villes/vilatges, a saisir depuis Admin > Vilatges -- source fiable exigee,
  jamais improvise, meme principe que Vertadièr/Duèl/Quiz).
- v0.8 : "Quiz Calandreta" (3e piste de quiz envisagee depuis le 13/09/2026,
  developpee ici sur le meme modele que Ven de l'occitan mais a 3 reponses
  possibles au lieu de vrai/faux -- culture occitane, geografia, pedagogia
  Calandreta). Nouvelle action manette "answer_3" (en plus de answer_1/
  answer_2 deja utilisees par Vertadièr) -- comme pour le Duèl, aucun bouton
  par defaut (plus de bouton de facade libre sur une manette SNES classique) :
  a assigner depuis Configuration, au clavier ou a la manette (voir plus bas,
  "clavier"). Contenu volontairement VIDE a la livraison, meme principe que
  Vertadièr/Duèl/Memòria vilatge : jamais improvise, a construire par Fabien
  avec une source fiable.
- v0.8 (demande de Fabien) : en plus du mapping manette (bouton/hat/axe),
  Configuration > Manette permet desormais d'assigner aussi une TOUCHE DE
  CLAVIER a chaque action -- les deux mecanismes COEXISTENT TOUJOURS (jamais
  l'un a la place de l'autre : "la fleche gauche de la manette ET aussi la
  fleche gauche du clavier"), contrairement aux 3 mecanismes manette entre eux
  (bouton/hat/axe), mutuellement exclusifs. Le clavier est capture directement
  cote NAVIGATEUR (kiosk.js, evenement `keydown`), pas cote serveur comme la
  manette (pygame) -- voir managers/settings_manager.py (get_gamepad_key_map)
  et static/js/kiosk.js. Le dispatch reutilise la route existante
  `POST /dev/action/<action>` (deja utilisee par /dev/panel), pas de nouvelle
  route necessaire cote jeu.
- v0.72 (revue de code) : "epoch" de manche (self._epoch, voir _bump_epoch_locked
  ci-dessous) ajoute a TOUS les minuteurs de jeu (mot/question/carte/fin de
  manche). Bug latent identifie en relisant le code : un threading.Timer cree
  APRES avoir relache self._lock (necessaire pour ne jamais tenir le lock
  pendant un broadcast websocket) pouvait echapper a l'annulation d'un
  go_to_menu()/nouvelle manche demarre entre-temps depuis un autre thread
  (manette ou tag NFC, chacun sur son propre thread) -- threading.Timer.cancel()
  n'a par ailleurs aucun effet si le timer a deja commence a s'executer.
  Consequence concrete avant ce correctif : un minuteur "fin de manche" ou
  "mot suivant" orphelin pouvait se declencher plus tard et interrompre une
  toute autre activite lancee entre-temps (ex. un Tròba termine, B appuye
  aussitot, un Duèl relance -- 12s plus tard l'ancien minuteur de fin de Tròba
  renvoyait brutalement au menu en pleine partie de Duèl). Desormais, chaque
  minuteur capture l'epoch courante a sa creation et son callback verifie
  qu'elle n'a pas change avant d'agir -- un minuteur perime devient un no-op
  silencieux plutot que d'agir sur un etat qui n'est plus le sien.
"""

import json
import logging
import random
import threading
import time

import config
from managers import escota_manager, records_manager, ressorsas_manager
from managers import label_manager, media_manager, object_manager, quiz_manager, vertadier_manager, village_manager

logger = logging.getLogger(__name__)

STATE_VEILLE = "veille"
STATE_DESCOBERTA = "descoberta"
STATE_MENU = "menu"
STATE_TROBA = "troba"
STATE_TROBA_FIN = "troba_fin"
STATE_VERTADIER = "vertadier"
STATE_VERTADIER_FIN = "vertadier_fin"
STATE_DUEL = "duel"
STATE_DUEL_FIN = "duel_fin"
STATE_MEMORIA = "memoria"
STATE_MEMORIA_FIN = "memoria_fin"
STATE_MEMORIA_VILATGE = "memoria_vilatge"
STATE_MEMORIA_VILATGE_FIN = "memoria_vilatge_fin"
# v0.9 : ecran intermediaire "Quantas cartas ?" entre le menu et le jeu
# lui-meme, un par variante (voir MEMORIA_VARIANTS/_open_memoria_choice) --
# remplace le tirage au sort de la v0.83.
STATE_MEMORIA_CHOICE = "memoria_choice"
STATE_MEMORIA_VILATGE_CHOICE = "memoria_vilatge_choice"
STATE_QUIZ = "quiz"
STATE_QUIZ_FIN = "quiz_fin"
# v1.8 : une seule tuile Quiz -- on choisit d'abord 1 jogador (Quiz, 3
# reponses) ou 2 jogadors (Duèl). Meme ecran de choix que la Memòria.
STATE_QUIZ_PLAYERS = "quiz_players"
# v1.8 : recòrds -- saisie des initiales apres une partie qui entre au top 10
# du jour, et tableaux « Uèi » / « De totjorn » (icone trophee du menu).
STATE_INITIALS = "initials"
STATE_RECORDS = "records"
# v1.8 : Escota occitan -- liste (filtre par rubrique) puis lecture
STATE_ESCOTA = "escota"
STATE_ESCOTA_PLAY = "escota_play"
ESCOTA_PAUSE_IDLE_SECONDS = 180   # en pause, retour au menu apres 3 min
ESCOTA_SEEK_SECONDS = 10
# « Anar mai luènh » -- liste des ressources (filtre par theme) puis fiche
STATE_ANAR = "anar"
STATE_ANAR_DETAIL = "anar_detail"
# v1.9 : Calandreta golut (l'alouette attrape les dessins qui tombent) et
# Qué ausisses ? (ecouter un mot, choisir l'image ou poser l'objet)
STATE_GOLUT = "golut"
STATE_GOLUT_FIN = "golut_fin"
STATE_QA = "que_ausisses"
STATE_QA_FIN = "que_ausisses_fin"
GOLUT_ROUND_SECONDS = 8
GOLUT_MIN_DRAWINGS = 3
GOLUT_SHIELD_ACTIONS = ("down", "quiz_b", "vertadier_no", "duel_p1_b")  # v1.95 : « 2 : s'aparar »
GOLUT_CARD_SECONDS = 2  # v1.95 : le jeu se fige ~1,6 s a chaque nouveau mot (marge du filet de securite)
GOLUT_FIN_DISPLAY_SECONDS = 9
# v1.98 : memes valeurs que GOLUT dans static/js/kiosk-jocs-v19.js
GOLUT_POINTS_GOOD, GOLUT_SERIES_STEP, GOLUT_ROUND_BONUS = 10, 5, 5
GOLUT_MAX_CATCH_PER_SECOND = 3
QA_CHOICES = 4
QA_FEEDBACK_SECONDS = 1.8
QA_IDLE_SECONDS = 90
QA_FIN_DISPLAY_SECONDS = 9
QA_ANSWER_ACTIONS = ("select", "quiz_a", "vertadier_yes")
QA_REPLAY_ACTIONS = ("quiz_b", "vertadier_no", "duel_p1_b")
# v1.94 : Ont es ? (jeu de la carte du village)
STATE_CARTA = "carta"
STATE_CARTA_FIN = "carta_fin"
CARTA_FEEDBACK_SECONDS = 3.2
CARTA_PARTNER_EXTRA_SECONDS = 2.5
CARTA_IDLE_SECONDS = 90
# v1.99 : le 1er toucher montre le nom du lieu, le 2e valide -- pas un double tap
CARTA_TOUCH_GUARD_SECONDS = 0.35
CARTA_FIN_DISPLAY_SECONDS = 9
# v1.98 : Tròba « sans limite de temps » abandonnee -> retour au menu
TROBA_IDLE_SECONDS = 180
# v1.8 : arcade epinglee -- avertissement une minute avant la fin du temps
ARCADE_WARNING_SECONDS = 60
INITIALS_SKIP_ACTIONS = ("vertadier_no", "quiz_b", "duel_p1_b", "back")  # « 2 : passar »
INITIALS_IDLE_SECONDS = 60
RECORDS_DISPLAY_SECONDS = 25
# v1.3 : jeu cache en cours (aprene, centre de jocs), lance depuis l'admin
# seulement -- voir managers/hidden_games.py. La borne ignore alors ses
# actions habituelles : c'est le jeu cache qui a la main.
STATE_EXTERNE = "externe"

# v1.03 : parties EN COURS pendant lesquelles poser un objet sur la maleta
# est ignore (voir on_tag_scanned) -- Tròba l'objècte n'y figure pas : le
# tag y sert justement a repondre.
GAME_IN_PROGRESS_STATES = (
    STATE_VERTADIER,
    STATE_DUEL,
    STATE_MEMORIA,
    STATE_MEMORIA_VILATGE,
    STATE_QUIZ,
    STATE_EXTERNE,
    STATE_INITIALS,
    STATE_ESCOTA_PLAY,
    STATE_GOLUT,
    STATE_QA,
    STATE_CARTA,
)

# v1.98 : ecrans de fin -- un objet pose n'y fait pas perdre un recòrd en attente
FIN_STATES = (
    STATE_TROBA_FIN, STATE_VERTADIER_FIN, STATE_DUEL_FIN, STATE_MEMORIA_FIN, STATE_MEMORIA_VILATGE_FIN,
    STATE_QUIZ_FIN, STATE_GOLUT_FIN, STATE_QA_FIN, STATE_CARTA_FIN,
)

# Activites du menu "Tria un jòc" -- UNIQUEMENT des jeux (v0.8 : "Cadre fotó"
# n'en fait plus partie, voir plus bas MENU_EXTRA_ICONS/docstring "icone Cadre
# fotó"). L'icone Admin n'est PAS non plus dans cette liste : elle occupe,
# avec l'icone Cadre fotó, un slot de navigation virtuel apres la derniere
# tuile (voir MENU_EXTRA_ICONS ci-dessous).
#
# v0.2 : "Ven de l'occitan" -- vrai/faux sur l'origine occitane d'un mot,
# reponse a la manette (X = Vertadièr, Y = Fals, voir input_bus.py). Comme
# pour "Tròba l'objècte", la tuile est toujours visible : si Fabien n'a pas
# encore saisi de mots depuis l'admin (vertadier_manager, CRUD dedie -- voir
# concept-borne-interactive.md, le contenu ne doit JAMAIS etre improvise ici),
# la selectionner affiche juste un menu_notice au lieu de planter (meme
# principe que "Pas assez d'objets tagués" pour Tròba l'objècte).
#
# v0.7 (15/09/2026) : "Duèl Occitan" -- jeu a 2 joueurs demande par Fabien.
# Question de culture/langue occitane avec 2 reponses possibles ; les DEUX
# joueurs repondent chacun de leur cote (voir duel_manager.py, STATE_DUEL
# plus bas, et managers/input_bus.py pour les 4 actions dediees
# duel_p1_a/duel_p1_b/duel_p2_a/duel_p2_b). Meme principe que Vertadièr : la
# tuile est toujours visible, un menu_notice s'affiche si aucune question
# n'est encore saisie plutot que de planter.
#
# v0.72 (15/09/2026) : "Memòria" -- piste bonus tranchee par Fabien (associer
# deux cartes qui vont ensemble), jeu 100% ecran/manette sans objet physique.
# v0.8 : "Memòria vilatge" (villes/vilatges FR/OC, voir MEMORIA_VARIANTS) et
# "Quiz Calandreta" (3 reponses possibles, voir STATE_QUIZ plus bas)
# rejoignent le menu, meme principe que les jeux precedents : la tuile est
# toujours visible, un menu_notice s'affiche si pas assez de contenu plutot
# que de planter.
#
# v1.8 : regroupement -- une seule tuile Memòria (themes : tous les objets,
# vilatges, etiquettes) et une seule tuile Quiz (1 ou 2 joueurs). Les
# variantes "memoria_vilatge" et "duel_occitan" restent des jeux a part
# entiere (etats, statistiques, reglages), mais ne sont plus des tuiles.
MENU_ACTIVITIES = [
    {"id": "troba_objecte", "label_oc": "Tròba l'objècte", "label_fr": "Trouve l'objet"},
    {"id": "vertadier", "label_oc": "Ven de l'occitan ?", "label_fr": "Vient de l'occitan ?"},
    {"id": "memoria", "label_oc": "Memòria", "label_fr": "Jeu de mémoire"},
    {"id": "quiz_calandreta", "label_oc": "Quiz", "label_fr": "1 ou 2 joueurs"},
    {"id": "calandreta_golut", "label_oc": "Calandreta golut", "label_fr": "Attrape les objets"},
    {"id": "que_ausisses", "label_oc": "Qué ausisses ?", "label_fr": "Écoute et choisis"},
    {"id": "carta", "label_oc": "Ont es ?", "label_fr": "Trouve le lieu"},
    {"id": "escota_occitan", "label_oc": "Escota occitan", "label_fr": "Sons et vidéos"},
    {"id": "anar_mai_luenh", "label_oc": "Anar mai luènh", "label_fr": "Pour aller plus loin"},
]

# Libelles des jeux qui ne sont plus des tuiles (admin, statistiques).
SUB_ACTIVITIES = [
    {"id": "duel_occitan", "label_oc": "Duèl Occitan", "label_fr": "Quiz à 2 joueurs"},
    {"id": "memoria_vilatge", "label_oc": "Memòria vilatge", "label_fr": "Vilas e vilatges"},
]

# v1.8 : score de la Memòria (proposition revue, §10 du cahier des charges)
MEMORIA_SCORE_BASE = 1000
MEMORIA_SCORE_PER_EXTRA_ATTEMPT = 25
MEMORIA_SCORE_PER_SECOND = 4
MEMORIA_STREAK_MIN = 3          # 3 paires d'affilee : +100, 4 : +150, 5 : +200...
MEMORIA_MIN_THEME_IMAGES = 6


def memoria_streak_bonus(streak):
    return 50 * (streak - 1) if streak >= MEMORIA_STREAK_MIN else 0


def memoria_score(total_pairs, attempts, seconds, bonus, large):
    """Detail du score de fin de Memòria. Jamais sous 0 ; x2 en grande partie."""
    extra = max(0, attempts - total_pairs)
    penalty_attempts = MEMORIA_SCORE_PER_EXTRA_ATTEMPT * extra
    penalty_time = MEMORIA_SCORE_PER_SECOND * int(seconds)
    subtotal = max(0, MEMORIA_SCORE_BASE - penalty_attempts - penalty_time + bonus)
    multiplier = 2 if large else 1
    return {"base": MEMORIA_SCORE_BASE, "extra_attempts": extra, "penalty_attempts": penalty_attempts,
            "penalty_time": penalty_time, "bonus": bonus, "multiplier": multiplier, "score": subtotal * multiplier}

# v0.8 : les deux icones virtuelles apres les tuiles de jeu (Cadre fotó, puis
# Admin) -- ni l'une ni l'autre n'est un "jeu" au sens de MENU_ACTIVITIES,
# toutes deux occupent un slot de navigation supplementaire (voir
# _move_menu_selection/_select_menu_activity). L'ordre de cette liste est
# l'ordre de navigation (index len(MENU_ACTIVITIES) = "diaporama", index
# len(MENU_ACTIVITIES) + 1 = "admin").
MENU_EXTRA_ICONS = ["diaporama", "admin"]

# v0.8 : les deux jeux "Memòria" partagent EXACTEMENT la meme mecanique
# (retourner 2 cartes ; meme "pair_id" -> paire figee, sinon refermeture
# apres un delai) -- seul le CONTENU differe (objets vs villages/vilatges),
# d'ou ce dict plutot que du code duplique. Voir start_memoria plus bas.
#
# v0.83 (16/09/2026) : "not_enough_notice" devient un gabarit avec {count}/
# {needed} -- Fabien a signale que la Memòria refusait de se lancer ("pas
# d'objet") alors que Tròba l'objècte, lui, trouvait bien des objets. Apres
# verification complete du code (aucun bug trouve dans la logique elle-meme,
# reproduite avec succes en local), l'explication la plus probable est un
# nombre d'objets ACTIFS reellement en dessous du minimum requis par la
# Memòria (5 desormais, voir MEMORIA_PAIR_COUNT_SMALL/config.py) -- un seuil
# que Tròba l'objècte n'a pas (il se contente d'UN SEUL objet tague). Le
# message affiche desormais le compte reel trouve vs necessaire, pour que ce
# genre de situation soit imediatement comprehensible cote kiosque plutot que
# de rester un simple "pas assez de contenu" enigmatique.
# v0.9 : "state_choice" -- l'ecran de choix de taille ("Quantas cartas ?"),
# ouvert par _open_memoria_choice AVANT start_memoria (voir plus bas).
MEMORIA_VARIANTS = {
    "memoria": {
        "state": STATE_MEMORIA,
        "state_fin": STATE_MEMORIA_FIN,
        "state_choice": STATE_MEMORIA_CHOICE,
        "label_oc": "Memòria",
        "not_enough_notice": "Pas pro d'objèctes actius per jogar a la Memòria ({count} trobat(s), {needed} necessaris al minimum).",
    },
    "memoria_vilatge": {
        "state": STATE_MEMORIA_VILATGE,
        "state_fin": STATE_MEMORIA_VILATGE_FIN,
        "state_choice": STATE_MEMORIA_VILATGE_CHOICE,
        "label_oc": "Memòria vilatge",
        "not_enough_notice": "Pas pro de vilatges saisits per jogar a la Memòria vilatge ({count} trobat(s), {needed} necessaris al minimum).",
    },
}

# v0.9 : les 2 tailles de partie proposees sur l'ecran de choix, dans l'ordre
# d'affichage (petite -> grande). Construit a partir de config.py pour que
# les deux restent toujours synchronises avec MEMORIA_PAIR_COUNT_SMALL/LARGE.
MEMORIA_CHOICE_OPTIONS = [config.MEMORIA_PAIR_COUNT_SMALL, config.MEMORIA_PAIR_COUNT_LARGE]



# v1.03 (revue de code) : temps RESTANT sur la question en cours, envoye
# dans le payload (champ "time_left", en secondes) pour que la barre de temps
# du kiosque reparte de la bonne position a chaque nouvel envoi d'etat. Avant,
# kiosk.js relancait la barre a 100 % a chaque payload sans retour visuel --
# ex. au Duèl, quand le joueur 1 repond, la barre de l'ecran repartait pleine
# alors que le minuteur du serveur, lui, continuait de tourner (le joueur 2
# croyait avoir plus de temps qu'en realite). Meme chose apres une
# reconnexion websocket ou un rechargement de la page.
def _arm_deadline_locked(game, seconds):
    """A appeler avec self._lock tenu, au demarrage du minuteur de la
    question courante. `deadline_index` rattache l'echeance a CETTE question :
    une echeance restee d'une question precedente n'est jamais reutilisee."""
    if game is None:
        return
    game["deadline"] = time.monotonic() + seconds
    game["deadline_index"] = game["index"]
    game["q_started"] = time.monotonic()  # v1.8 : temps de reponse (recòrds)


# v1.94 : Ont es ? -- direction -> (dx, dy) ; le viseur va au picto le plus
# proche dans un cone de 60 degres autour de la direction (distances corrigees
# du rapport largeur / hauteur de la carte), sinon au plus proche du demi-plan.
CARTA_DIRECTIONS = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}


def carta_next_point(points, current_id, direction, ratio=2.0):
    vec = CARTA_DIRECTIONS.get(direction)
    cur = next((p for p in points if p["id"] == current_id), None)
    if vec is None or cur is None:
        return points[0]["id"] if points else None
    best = None
    for p in points:
        if p["id"] == cur["id"]:
            continue
        dx = (p["x"] - cur["x"]) * ratio
        dy = p["y"] - cur["y"]
        along = dx * vec[0] + dy * vec[1]
        if along <= 1e-6:
            continue
        across = abs(dx * vec[1] - dy * vec[0])
        dist = (dx * dx + dy * dy) ** 0.5
        in_cone = across <= along * 1.733   # tan(60 deg)
        key = (0 if in_cone else 1, dist + across * 0.6)
        if best is None or key < best[0]:
            best = (key, p["id"])
    return best[1] if best else cur["id"]


def _clock_stop_locked(game, key="total_ms"):
    """v1.8 : ajoute au temps total le temps passe sur la question en cours
    (bonne ou mauvaise reponse, temps ecoule, objet passe)."""
    if game is None or game.get("q_started") is None:
        return
    game[key] = game.get(key, 0) + int((time.monotonic() - game["q_started"]) * 1000)
    game["q_started"] = None


def _time_left(game):
    """Secondes restantes (arrondies) sur la question en cours, ou None si le
    minuteur n'est pas (encore) arme pour elle -- le client repart alors de la
    duree complete, ce qui est exact puisque le minuteur est arme juste apres
    l'envoi de l'etat."""
    if game is None or game.get("feedback") is not None:
        return None
    deadline = game.get("deadline")
    if deadline is None or game.get("deadline_index") != game.get("index"):
        return None
    return round(max(0.0, deadline - time.monotonic()), 2)

def duel_question_from_quiz(question, rng=random):
    """v1.41 : question du Quiz (3 reponses) -> question du Duèl (2 reponses) :
    la bonne reponse et UNE des deux mauvaises, tiree au hasard, dans un ordre
    lui aussi tire au hasard (la bonne reponse n'est pas toujours en A)."""
    correct = question["correct_choice"]
    wrong = rng.choice([c for c in ("a", "b", "c") if c != correct])
    pair = [question[f"choice_{correct}"], question[f"choice_{wrong}"]]
    correct_first = rng.random() < 0.5
    if not correct_first:
        pair.reverse()
    return {
        "id": question["id"],
        "question_fr": question["question_fr"],
        "choice_a": pair[0],
        "choice_b": pair[1],
        "correct_choice": "a" if correct_first else "b",
        "explanation": question.get("explanation"),
    }


def golut_max_score(good, rounds):
    """Score le plus haut possible avec `good` bons objets (une seule serie)."""
    return GOLUT_POINTS_GOOD * good + GOLUT_SERIES_STEP * good * (good + 1) // 2 + GOLUT_ROUND_BONUS * rounds


class GameController:
    def __init__(self, socketio, app):
        self.socketio = socketio
        self.app = app

        # Le MENU (ecran d'accueil) est l'etat de demarrage depuis le
        # 14/09/2026 -- voir docstring.
        self.state = STATE_MENU
        self.current_object = None
        self.menu_index = 0
        self.menu_notice = None
        self.troba = None  # dict {words, index, score, feedback} pendant une manche
        self.vertadier = None  # dict {words, index, score, feedback} pendant une manche
        self.duel = None  # dict {questions, index, score_p1, score_p2, answered_p1, answered_p2, feedback}
        # v0.8 : "memoria" sert desormais aux DEUX variantes (memoria/memoria_vilatge,
        # voir MEMORIA_VARIANTS) -- self.memoria["activity_id"] dit laquelle est en
        # cours. dict {activity_id, cards, cursor, flipped, matched, attempts, feedback, total_pairs}.
        self.memoria = None
        # v0.9 : dict {activity_id, eligible_count, selected_index, notice}
        # pendant que l'ecran de choix "Quantas cartas ?" est affiche (entre
        # le menu et start_memoria) -- voir _open_memoria_choice.
        self.memoria_choice = None
        self.quiz_players = None  # v1.8 : ecran « Quants jogadors ? »
        self.pending_record = None  # v1.8 : recòrd a inscrire apres l'ecran de fin
        self.initials = None
        self.records_view = None
        self.golut = None  # v1.9 : {id, rounds, items, duration, jump}
        self.carta = None  # v1.94 : Ont es ?
        self.qa = None     # v1.9 : {mode, words, index, choices, cursor, score, feedback, show_word}
        self.anar = None  # {items, temas, tema_index, selected_index, detail}
        self.escota = None  # v1.8 : {items, rubrics, rubric_index, selected_index, playing, paused}
        self.quiz = None  # dict {questions, index, score, feedback} pendant une manche -- v0.8
        # v1.3 : jeu cache en cours (STATE_EXTERNE). `external` : infos
        # affichees par le kiosque {kind, title, step, error} ;
        # `_external_handler` : objet qui pilote ce jeu (on_action, on_stopped),
        # voir managers/hidden_games.py.
        self.external = None
        self._external_handler = None

        self._idle_timer = None
        self._troba_word_timer = None
        self._troba_hint_timer = None  # v1.8 : indice a la moitie du temps
        self._troba_feedback_timer = None
        self._troba_fin_timer = None
        self._vertadier_word_timer = None
        self._vertadier_feedback_timer = None
        self._vertadier_fin_timer = None
        self._duel_question_timer = None
        self._duel_feedback_timer = None
        self._duel_fin_timer = None
        self._memoria_reveal_timer = None
        self._memoria_fin_timer = None
        self._quiz_word_timer = None
        self._quiz_feedback_timer = None
        self._quiz_fin_timer = None
        self._arcade_warn_timer = None
        self._arcade_stop_timer = None
        self._golut_end_timer = None
        self._golut_fin_timer = None
        self._qa_word_timer = None
        self._qa_timeout_timer = None
        self._qa_feedback_timer = None
        self._qa_fin_timer = None
        self._carta_hint_timer = None
        self._carta_timeout_timer = None
        self._carta_feedback_timer = None
        self._carta_fin_timer = None
        self._lock = threading.Lock()
        # v1.03 (revue de code) : verrou de SERIALISATION des evenements
        # entrants (actions manette/clavier, tags NFC, callbacks de
        # minuteurs). Avant, chaque evenement lisait l'etat sous self._lock
        # puis agissait dans une AUTRE section critique : deux evenements
        # quasi simultanes (ex. un appui clavier qui envoie 2 actions en
        # parallele, ou une reponse qui arrive pile quand le minuteur de
        # retour visuel fait avancer la question) pouvaient s'intercaler
        # entre les deux, d'ou une reponse traitee sur la mauvaise question
        # (IndexError sur la derniere) ou un verrou anti double-appui
        # contourne. Un seul evenement est desormais traite a la fois, du
        # debut a la fin. RLock : un meme thread peut le reprendre sans
        # blocage (ex. go_to_menu appele depuis on_action). Toujours pris
        # AVANT self._lock, jamais l'inverse -- aucun risque d'interblocage.
        self._dispatch_lock = threading.RLock()

        # v1.5 : jeux proposes / interface / veille automatique (Configuracion),
        # relus par reload_settings() apres chaque enregistrement dans l'admin.
        self.menu_activities = list(MENU_ACTIVITIES)
        self.menu_extras = list(MENU_EXTRA_ICONS)
        self.menu_columns = 3          # mesure par l'ecran de la borne (set_menu_columns)
        self.ui = {}
        self.diaporama_settings = {}
        # v1.92 : evenement en cours (event_manager), relu par reload_settings
        self.event = None
        self._event_signature = None
        self._reload_pending = False  # v1.98 : theme change en pleine partie
        self._veille_timer = None
        self._veille_token = 0
        self._veille_reason_idle = None  # secondes d'inactivite ayant declenche la veille (statistiques)

        # v0.72 : "epoch" de manche, incrementee a chaque entree dans un etat
        # de haut niveau (go_to_veille/go_to_menu/start_troba/start_vertadier/
        # start_duel/start_memoria/start_quiz). Voir _bump_epoch_locked et
        # _start_epoch_timer ci-dessous -- protege contre les minuteurs
        # perimes (docstring en tete de fichier, "v0.72 (revue de code)").
        self._epoch = 0
        # v0.10 : verrou d'entree anti double-declenchement (voir
        # config.ACTION_LOCKOUT_SECONDS et on_action ci-dessous).
        self._input_lockout_until = 0.0
        self.reload_settings(broadcast=False)
        self._arm_veille_timer()
        self._start_event_watch()

    # --- evenements entrants ------------------------------------------------

    def on_tag_scanned(self, uid):
        with self.app.app_context():
            obj = object_manager.get_object_by_tag_uid(uid)
        if obj is None:
            logger.info("Tag %s scanne mais associe a aucun objet actif", uid)
            return
        obj = dict(obj)
        # v1.8 : la puce de la fiche affiche les etiquettes (plus l'ancienne categorie)
        with self.app.app_context():
            obj["category"] = " · ".join(l["name_oc"] for l in label_manager.labels_for_object(obj["id"]))

        with self._dispatch_lock:
            with self._lock:
                state = self.state
            if state == STATE_TROBA:
                self._handle_troba_answer(obj)
                return
            if state == STATE_QA:
                # v1.9 : variante NFC -- poser l'objet entendu
                with self._lock:
                    nfc = self.qa is not None and self.qa["mode"] == "nfc"
                if nfc:
                    self._handle_qa_answer(object_id=obj["id"])
                    return

            # v1.03 (revue de code) : poser un objet n'interrompt plus une
            # partie en cours. Avant, un tag scanne pendant Vertadièr, le
            # Duèl, le Quiz ou le Memòria basculait directement sur
            # Descobèrta et abandonnait la partie -- contraire a la regle
            # ecrite en tete de ce fichier ("poser un objet ouvre DESCOBERTA
            # depuis le MENU ou la VEILLE") et facile a declencher sur un
            # stand (un enfant qui manipule les objets pendant qu'un autre
            # joue). Les ecrans "hors partie" (menu, veille, Descobèrta,
            # ecrans de choix et de fin) restent ouverts a la decouverte.
            if state in GAME_IN_PROGRESS_STATES:
                logger.info("Tag %s ignore : partie en cours (%s)", uid, state)
                return
            with self._lock:
                record_waiting = state in FIN_STATES and self.pending_record is not None
            if record_waiting:
                # v1.98 : les initiales seront demandees juste apres cet ecran
                logger.info("Tag %s ignore : recòrd en attente (%s)", uid, state)
                return

            self._cancel_all_timers()
            with self._lock:
                self._bump_epoch_locked()
                self.state = STATE_DESCOBERTA
                self.current_object = obj
                self.troba = None
                self.vertadier = None
                self.duel = None
                self.memoria = None
                self.memoria_choice = None
                self.quiz = None
            self._broadcast_state()
            self._reset_idle_timer()

    def on_action(self, action):
        """Appelee par l'InputBus (manette). Le sens d'une action depend de
        l'ecran courant -- c'est ce dispatcher qui fait le lien, jamais
        l'InputBus lui-meme (qui ne connait que des boutons, voir la couche
        d'abstraction manette/actions logiques du concept).

        v0.10 (signale par Fabien) : ignore toute action recue pendant le
        verrou d'entree qui suit une transition d'ecran (voir
        _bump_epoch_locked). Sans ca, un bouton assigne a LA FOIS a "select"
        (valider une tuile de menu) et a une action de reponse du jeu qui
        s'ouvre (ex. "answer_1") declenche les deux actions l'une derriere
        l'autre au meme appui : la 1ere fait entrer dans le jeu, la 2e est
        alors traitee comme une reponse DANS ce jeu et valide sa premiere
        question sans que le joueur l'ait choisi. Verifie AVANT toute autre
        logique, pour
        qu'aucune action ne puisse jamais passer au travers.

        v1.03 : tout le traitement se fait sous self._dispatch_lock (voir
        __init__) -- le test du verrou d'entree et la lecture de l'ecran
        courant ne peuvent plus etre separes par une autre action traitee
        en parallele (ex. deux requetes clavier simultanees)."""
        with self._dispatch_lock:
            with self._lock:
                if time.monotonic() < self._input_lockout_until:
                    return
            if action == "back":
                # v1.03 : evenement ponctuel pour la page de connexion admin
                # (voir templates/admin/login.html) -- un visiteur qui
                # selectionne l'icone Admin a la manette atterrit sur le
                # formulaire de PIN, ou le navigateur n'ecoute plus la manette
                # : sans ca, impossible d'en ressortir sans clavier/souris.
                # L'ecran du kiosque lui-meme ignore cet evenement.
                self.socketio.emit("kiosk_back", {}, namespace="/kiosk")
            self._dispatch_action(action)

    def on_pointer(self, kind, index=None, choice=None):
        """v1.2 (version de demo) : clic souris sur un element precis de
        l'ecran -- tuile du menu ou de "Quantas cartas ?", carte Memòria,
        reponse du Duèl. Equivaut a deplacer la selection jusqu'a cet element
        puis a valider, en une fois. Memes garde-fous que on_action (verrou
        d'entree, traitement un par un). Les reponses de Vertadièr/Quiz et
        les ecrans "n'importe quelle action" passent par on_action."""
        with self._dispatch_lock:
            with self._lock:
                if time.monotonic() < self._input_lockout_until:
                    return
                state = self.state
            if kind == "menu" and state == STATE_MENU:
                slot_count = len(self.menu_activities) + len(self.menu_extras)
                if isinstance(index, int) and 0 <= index < slot_count:
                    with self._lock:
                        self.menu_index = index
                    self._select_menu_activity()
            elif kind == "memoria_choice" and state in (STATE_MEMORIA_CHOICE, STATE_MEMORIA_VILATGE_CHOICE,
                                                         STATE_QUIZ_PLAYERS):
                with self._lock:
                    valid = isinstance(index, int) and 0 <= index < self._choice_option_count_locked()
                    if valid and state == STATE_QUIZ_PLAYERS and self.quiz_players is not None:
                        self.quiz_players["selected_index"] = index
                    elif valid and self.memoria_choice is not None:
                        self.memoria_choice["selected_index"] = index
                if valid:
                    self._confirm_memoria_choice()
            elif kind == "memoria_card" and state in (STATE_MEMORIA, STATE_MEMORIA_VILATGE):
                with self._lock:
                    valid = (
                        self.memoria is not None
                        and self.memoria["feedback"] is None
                        and isinstance(index, int)
                        and 0 <= index < len(self.memoria["cards"])
                    )
                    if valid:
                        self.memoria["cursor"] = index
                if valid:
                    self._flip_memoria_card()
            elif kind == "duel" and state == STATE_DUEL and choice in ("a", "b"):
                # Une seule souris pour deux joueurs : le clic repond pour le
                # joueur 1, puis pour le joueur 2 s'il a deja repondu.
                with self._lock:
                    player = "p1" if self.duel is not None and self.duel["answered_p1"] is None else "p2"
                self._handle_duel_answer(player, choice)

    def _dispatch_action(self, action):
        """Corps de on_action (voir sa docstring), toujours appele sous
        self._dispatch_lock."""
        with self._lock:
            handler = self._external_handler if self.state == STATE_EXTERNE else None
        if handler is not None:
            # v1.3 : jeu cache en cours -- les actions vont au jeu (ex. manette
            # convertie en touches sur aprene), jamais aux ecrans de la borne.
            handler.on_action(action)
            return
        with self._lock:
            state = self.state

        if state == STATE_VEILLE:
            # N'importe quelle action ouvre le menu : "diaporama en veille,
            # une action relance le menu" (concept-borne-interactive.md).
            self.go_to_menu()

        elif state == STATE_DESCOBERTA:
            if action == "back":
                self.go_to_menu()

        elif state == STATE_MENU:
            # v0.9 : "up"/"down" acceptes en plus de "left"/"right", demande
            # par Fabien -- la grille de tuiles s'affiche sur plusieurs
            # rangees (CSS responsive, nombre de colonnes non fixe cote
            # serveur, contrairement a la grille Memòria plus bas), donc pas
            # de vrai deplacement 2D possible ici sans le savoir : haut/bas
            # se comportent comme gauche/droite (meme liste, meme ordre) --
            # au moins la fleche qu'on presse instinctivement fait toujours
            # quelque chose de coherent, plutot que rien du tout.
            # v1.5 : haut / bas changent de rangee (nombre de colonnes mesure
            # par l'ecran de la borne, voir set_menu_columns) ; avant, ils
            # faisaient comme gauche / droite.
            if action == "left":
                self._move_menu_selection(-1)
            elif action == "right":
                self._move_menu_selection(1)
            elif action in ("up", "down"):
                self._move_menu_row(-1 if action == "up" else 1)
            elif action == "select":
                self._select_menu_activity()
            # "back" ne fait rien ici : le menu est deja l'ecran d'accueil,
            # il n'y a nulle part "en arriere" ou revenir.

        elif state == STATE_TROBA:
            if action == "back":
                self.go_to_menu()
            elif action == "troba_skip":
                # v1.5 : « passer cet objet » (bouton propre a Tròba).
                self._skip_troba_word()
            # les autres actions ne font rien : dans ce jeu on repond en
            # posant un objet, pas a la manette.

        elif state == STATE_TROBA_FIN:
            # n'importe quelle action saute l'attente et revient au menu
            self._after_fin()

        elif state == STATE_VERTADIER:
            if action == "back":
                self.go_to_menu()
            elif action in ("vertadier_yes", "vertadier_no"):
                # v1.5 : boutons propres a ce jeu (avant : answer_1/answer_2,
                # partages avec le Quiz) -- voir settings_manager.LEGACY_ACTIONS.
                self._handle_vertadier_answer(answered_occitan=(action == "vertadier_yes"))

        elif state == STATE_VERTADIER_FIN:
            self._after_fin()

        elif state == STATE_DUEL:
            if action == "back":
                self.go_to_menu()
            elif action in ("duel_p1_a", "duel_p1_b"):
                self._handle_duel_answer("p1", "a" if action == "duel_p1_a" else "b")
            elif action in ("duel_p2_a", "duel_p2_b"):
                self._handle_duel_answer("p2", "a" if action == "duel_p2_a" else "b")

        elif state == STATE_DUEL_FIN:
            self._after_fin()

        elif state in (STATE_MEMORIA_CHOICE, STATE_MEMORIA_VILATGE_CHOICE, STATE_QUIZ_PLAYERS):
            # v0.9 : ecran "Quantas cartas ?" -- un choix binaire (petite/
            # grande taille), gauche/droite ET haut/bas font tous les deux
            # basculer entre les 2 options (peu importe l'orientation visuelle
            # choisie pour les 2 tuiles, les 4 directions restent utiles).
            if action == "back":
                self.go_to_menu()
            elif action in ("left", "up"):
                self._move_memoria_choice_selection(-1)
            elif action in ("right", "down"):
                self._move_memoria_choice_selection(1)
            elif action == "select":
                self._confirm_memoria_choice()

        elif state in (STATE_MEMORIA, STATE_MEMORIA_VILATGE):
            if action == "back":
                self.go_to_menu()
            elif action == "left":
                self._move_memoria_cursor(-1)
            elif action == "right":
                self._move_memoria_cursor(1)
            elif action == "up":
                # v0.9 (demande par Fabien) : la grille de cartes utilise
                # desormais un nombre de colonnes FIXE cote serveur ET cote
                # CSS (config.MEMORIA_GRID_COLUMNS, voir config.py) -- monter
                # d'une rangee, c'est donc simplement reculer le curseur de ce
                # nombre de positions dans la liste a plat des cartes.
                # _move_memoria_cursor fait deja un modulo sur le total, qui
                # est toujours un multiple exact de MEMORIA_GRID_COLUMNS (12
                # ou 24 cartes / 6 colonnes) : la colonne du curseur est donc
                # toujours preservee, y compris en cas de rebouclage haut/bas.
                self._move_memoria_cursor(-config.MEMORIA_GRID_COLUMNS)
            elif action == "down":
                self._move_memoria_cursor(config.MEMORIA_GRID_COLUMNS)
            elif action == "select":
                self._flip_memoria_card()

        elif state in (STATE_MEMORIA_FIN, STATE_MEMORIA_VILATGE_FIN):
            self._after_fin()

        elif state == STATE_QUIZ:
            if action == "back":
                self.go_to_menu()
            elif action in ("quiz_a", "quiz_b", "quiz_c"):
                self._handle_quiz_answer(action[-1])

        elif state == STATE_QUIZ_FIN:
            self._after_fin()

        elif state == STATE_INITIALS:
            if action in INITIALS_SKIP_ACTIONS:
                self._skip_initials()
            elif action in ("up", "down"):
                self._change_initial(-1 if action == "up" else 1)
            elif action in ("left", "right"):
                self._move_initial(-1 if action == "left" else 1)
            elif action in ("select", "vertadier_yes", "quiz_a"):
                self._save_initials()

        elif state == STATE_GOLUT:
            if action == "back":
                self.go_to_menu()
            elif action in ("left", "right", "select", "up"):
                # Le jeu se deroule dans la page de la borne (canvas) : les
                # appuis de la manette lui sont transmis.
                self.socketio.emit("golut_input", {"action": "jump" if action in ("select", "up") else action},
                                   namespace="/kiosk")
            elif action in GOLUT_SHIELD_ACTIONS:
                # v1.95 « s'aparar » : bouton 2 (ou bas) = ailes sur la tete
                self.socketio.emit("golut_input", {"action": "shield"}, namespace="/kiosk")

        elif state == STATE_QA:
            if action == "back":
                self.go_to_menu()
            elif action in QA_REPLAY_ACTIONS:
                self._qa_replay()
            elif action in ("left", "right", "up", "down"):
                self._move_qa_cursor(-1 if action in ("left", "up") else 1)
            elif action in QA_ANSWER_ACTIONS:
                self._handle_qa_answer()

        elif state == STATE_CARTA:
            if action == "back":
                self.go_to_menu()
            elif action in QA_REPLAY_ACTIONS:
                self._carta_replay()
            elif action in CARTA_DIRECTIONS:
                self._move_carta_cursor(action)
            elif action in QA_ANSWER_ACTIONS:
                self._handle_carta_answer()

        elif state in (STATE_GOLUT_FIN, STATE_QA_FIN, STATE_CARTA_FIN):
            if action in ("select", "back", "quiz_a", "vertadier_yes"):
                self._after_fin()

        elif state == STATE_ESCOTA:
            if action in ("left", "right"):
                self._move_escota(-1 if action == "left" else 1)
            elif action in ("up", "down"):
                self._move_escota_rubric(-1 if action == "up" else 1)
            elif action == "select":
                self._play_escota()
            elif action == "back":
                self.go_to_menu()

        elif state == STATE_ANAR:
            if action in ("left", "right"):
                self._move_anar(-1 if action == "left" else 1)
            elif action in ("up", "down"):
                self._move_anar_tema(-1 if action == "up" else 1)
            elif action == "select":
                self._open_anar_detail()
            elif action == "back":
                self.go_to_menu()

        elif state == STATE_ANAR_DETAIL:
            if action in ("left", "right"):
                self._move_anar(-1 if action == "left" else 1, detail=True)
            elif action in ("select", "back"):
                self._anar_back_to_list()

        elif state == STATE_ESCOTA_PLAY:
            if action == "select":
                self._escota_toggle_pause()
            elif action in ("left", "right"):
                self._escota_control({"cmd": "seek", "delta": ESCOTA_SEEK_SECONDS * (-1 if action == "left" else 1)})
            elif action in ("up", "down"):
                self._escota_control({"cmd": "scroll", "delta": -1 if action == "up" else 1})
            elif action == "back":
                self._escota_back_to_list()

        elif state == STATE_RECORDS:
            if action in ("left", "right"):
                self._move_records_board(-1 if action == "left" else 1)
            elif action in ("up", "down"):
                with self._lock:
                    if self.records_view is not None:
                        self.records_view["scope"] = "all" if self.records_view["scope"] == "day" else "day"
                self._broadcast_state()
                self._reset_idle_timer(RECORDS_DISPLAY_SECONDS)
            else:
                self.go_to_menu()

    # --- v1.9 : Calandreta golut ------------------------------------------------------

    def _objects_for_labels(self, objects, game_id):
        # v1.98 : une etiquette supprimee depuis ne filtre plus rien
        label_ids = label_manager.existing_ids(self._game_setting(game_id, "labels", []))
        if not label_ids:
            return objects
        allowed = label_manager.object_ids_with_labels(label_ids) or set()
        return [o for o in objects if o["id"] in allowed]

    def start_golut(self):
        """Une partie : un mot par tour (8 s), l'alouette attrape les dessins
        qui correspondent. Le jeu tourne dans la page de la borne, qui renvoie
        le score a la fin (golut_finished)."""
        with self.app.app_context():
            objects = self._objects_for_labels([dict(o) for o in object_manager.list_game_drawings()], "calandreta_golut")
        if len(objects) < GOLUT_MIN_DRAWINGS:
            # v1.91 : la photo de l'objet ne suffit pas -- il faut le « dessin
            # pour les jeux » (PNG transparent, case cochee). Detail dans
            # l'admin : Configuracion > Jòcs > Calandreta golut > Contenu.
            self.go_to_menu(notice=f"Calandreta golut : cal almens {GOLUT_MIN_DRAWINGS} dessenhs validats "
                                   f"(ara : {len(objects)}). Una fòto basta pas : apondre lo « Dessin pour les jeux » "
                                   "(PNG transparent) de cada objècte.")
            return
        duration = int(self._game_setting("calandreta_golut", "duration", 60))
        n_rounds = max(1, -(-duration // GOLUT_ROUND_SECONDS))
        order, rounds = [], []
        while len(rounds) < n_rounds:
            if not order:
                order = random.sample(objects, len(objects))
                if rounds and order[0]["id"] == rounds[-1]["id"] and len(order) > 1:
                    order.append(order.pop(0))
            obj = order.pop(0)
            # v1.97 : que le mot occitan (ni dessin ni francais : ce serait la reponse)
            rounds.append({"id": obj["id"], "name_oc": obj["name_oc"],
                           "audio": "/media/objects/audio/" + obj["audio_filename"] if obj.get("audio_filename") else None})
        items = [{"id": o["id"], "drawing": "/media/objects/drawings/" + o["drawing_filename"]} for o in objects]
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_GOLUT
            self.golut = {"id": self._epoch, "rounds": rounds, "items": items, "duration": duration,
                          "round_seconds": GOLUT_ROUND_SECONDS,
                          "jump": bool(self._game_setting("calandreta_golut", "jump", True)),
                          "shield": bool(self._game_setting("calandreta_golut", "shield", True)), "result": None}
        self._broadcast_state()
        # Filet de securite : page de la borne fermee ou rechargee en pleine partie.
        self._start_epoch_timer("_golut_end_timer", duration + 30 + GOLUT_CARD_SECONDS * n_rounds, self.go_to_menu)

    def golut_finished(self, game_id, result):
        """Score envoye par la page de la borne a la fin de la partie."""
        with self._dispatch_lock:
            with self._lock:
                golut = self.golut
                if self.state != STATE_GOLUT or golut is None or golut["id"] != game_id:
                    return False

            def num(key, maximum):
                try:
                    return max(0, min(maximum, int(result.get(key) or 0)))
                except (TypeError, ValueError):
                    return 0
            # Rien d'impossible n'entre dans les recòrds, mais un vrai score
            # n'est jamais rogne (v1.98) : le maximum est celui d'une serie
            # sans faute avec ce nombre de bons objets (voir golut_max_score).
            good = num("good", GOLUT_MAX_CATCH_PER_SECOND * golut["duration"])
            res = {"score": num("score", golut_max_score(good, len(golut["rounds"]))), "good": good, "bad": num("bad", 500),
                   "best_streak": num("best_streak", 500), "rounds_full": num("rounds_full", len(golut["rounds"]))}
            self._cancel_all_timers()
            with self._lock:
                self._bump_epoch_locked()
                self.state = STATE_GOLUT_FIN
                golut["result"] = res
            self._prepare_record("calandreta_golut", res["score"], 0, f"{res['score']} ponches")
            self._broadcast_state()
            self._start_fin_timer("_golut_fin_timer", GOLUT_FIN_DISPLAY_SECONDS)
            return True

    def _golut_payload(self, state):
        with self._lock:
            golut = dict(self.golut or {})
        if not golut:
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}
        if state == STATE_GOLUT_FIN:
            return {"state": state, **(golut["result"] or {"score": 0})}
        return {"state": state, **{k: golut[k] for k in ("id", "rounds", "items", "duration", "round_seconds", "jump", "shield")}}

    # --- v1.9 : Qué ausisses ? ------------------------------------------------------------

    def _qa_mode(self):
        return "nfc" if self._game_setting("que_ausisses", "mode", "images") == "nfc" else "images"

    def start_qa(self):
        mode = self._qa_mode()
        with self.app.app_context():
            if mode == "nfc":
                pool = [dict(o) for o in object_manager.list_objects_with_tag(only_active=True)]
            else:
                pool = [dict(o) for o in object_manager.list_objects(only_active=True) if o["image_filename"]]
            pool = [o for o in self._objects_for_labels(pool, "que_ausisses") if o.get("audio_filename")]
        need = 2 if mode == "nfc" else QA_CHOICES
        if len(pool) < need:
            what = "un son e un tag NFC" if mode == "nfc" else "un son e un imatge"
            self.go_to_menu(notice=f"Qué ausisses ? : cal almens {need} objèctes amb {what}.")
            return
        count = int(self._game_setting("que_ausisses", "count", 10))
        words = random.sample(pool, min(count, len(pool)))
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_QA
            self.qa = {"mode": mode, "pool": pool, "words": words, "index": -1, "score": 0, "total_ms": 0,
                       "rules": self._qa_rules()}
        self._next_qa_word()

    def _qa_rules(self):
        """v1.92 : temps par mot, indice (mot ecrit) a la moitie du temps,
        points doubles avant l'indice."""
        get = lambda key, default: self._game_setting("que_ausisses", key, default)  # noqa: E731
        hint = bool(get("hint", True))
        return {"seconds": int(get("word_seconds", 20)), "hint": hint,
                "double": bool(get("double", True)) and hint, "blanks": bool(get("blanks", False))}

    def _next_qa_word(self):
        with self._lock:
            qa = self.qa
            if qa is None:
                return
            qa["index"] += 1
            if qa["index"] >= len(qa["words"]):
                self.state = STATE_QA_FIN
                finished = True
            else:
                finished = False
                target = qa["words"][qa["index"]]
                choices = []
                if qa["mode"] == "images":
                    others = [o for o in qa["pool"] if o["id"] != target["id"]]
                    choices = random.sample(others, QA_CHOICES - 1) + [target]
                    random.shuffle(choices)
                qa.update(choices=choices, cursor=0, feedback=None, answered=None, show_word=False,
                          q_started=time.monotonic(), replay=0, points=0)
            rules = qa["rules"]
        if finished:
            self._cancel_all_timers()
            self._prepare_record("que_ausisses", qa["score"], qa["total_ms"], f"{qa['score']} ponches")
            self._broadcast_state()
            self._start_fin_timer("_qa_fin_timer", QA_FIN_DISPLAY_SECONDS)
            return
        self._broadcast_state()
        if rules["hint"]:
            self._start_epoch_timer("_qa_word_timer", rules["seconds"] / 2, self._qa_show_word)
        self._start_epoch_timer("_qa_timeout_timer", rules["seconds"], self._qa_timeout)
        self._reset_idle_timer(QA_IDLE_SECONDS)

    def _qa_timeout(self):
        with self._lock:
            if self.state != STATE_QA or self.qa is None or self.qa["feedback"] is not None:
                return
        self._handle_qa_answer(timeout=True)

    def _qa_show_word(self):
        with self._lock:
            if self.state != STATE_QA or self.qa is None or self.qa["feedback"] is not None:
                return
            self.qa["show_word"] = True
        self._broadcast_state()

    def _qa_replay(self):
        with self._lock:
            if self.state != STATE_QA or self.qa is None:
                return
            self.qa["replay"] += 1
        self._broadcast_state()
        self._reset_idle_timer(QA_IDLE_SECONDS)

    def _move_qa_cursor(self, delta):
        with self._lock:
            if self.state != STATE_QA or self.qa is None or self.qa["feedback"] is not None or not self.qa["choices"]:
                return
            self.qa["cursor"] = (self.qa["cursor"] + delta) % len(self.qa["choices"])
        self._broadcast_state()
        self._reset_idle_timer(QA_IDLE_SECONDS)

    def select_qa(self, index):
        """Clic / toucher sur une image."""
        with self._dispatch_lock:
            with self._lock:
                if self.state != STATE_QA or self.qa is None or not 0 <= index < len(self.qa["choices"] or []):
                    return
                self.qa["cursor"] = index
            self._handle_qa_answer()

    def _handle_qa_answer(self, object_id=None, timeout=False):
        with self._lock:
            qa = self.qa
            if self.state != STATE_QA or qa is None or qa["feedback"] is not None:
                return
            target = qa["words"][qa["index"]]
            if timeout:
                object_id = None
            elif object_id is None:
                if not qa["choices"]:
                    return
                object_id = qa["choices"][qa["cursor"]]["id"]
            correct = object_id is not None and object_id == target["id"]
            points = (2 if qa["rules"]["double"] and not qa["show_word"] else 1) if correct else 0
            qa["feedback"] = "timeout" if timeout else ("correct" if correct else "wrong")
            qa["answered"] = object_id
            qa["points"] = points
            qa["show_word"] = True
            _clock_stop_locked(qa)
            qa["score"] += points
        self._cancel_idle_timer()
        for name in ("_qa_word_timer", "_qa_timeout_timer"):
            timer = getattr(self, name, None)
            if timer:
                timer.cancel()
        self._broadcast_state()
        self._start_epoch_timer("_qa_feedback_timer", QA_FEEDBACK_SECONDS, self._next_qa_word)

    def _qa_payload(self, state):
        with self._lock:
            qa = dict(self.qa or {})
        if not qa:
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}
        total = len(qa["words"])
        rules = qa["rules"]
        max_score = total * (2 if rules["double"] else 1)
        if state == STATE_QA_FIN:
            return {"state": state, "score": qa["score"], "total": total, "max_score": max_score}
        target = qa["words"][qa["index"]]
        running = qa["feedback"] is None and qa.get("q_started") is not None
        spent = int((time.monotonic() - qa["q_started"]) * 1000) if running else 0
        payload = {
            "state": state, "mode": qa["mode"], "index": qa["index"], "total": total, "score": qa["score"],
            "max_score": max_score, "audio": "/media/objects/audio/" + target["audio_filename"],
            "replay": qa["replay"], "word_key": f"{qa['index']}", "cursor": qa["cursor"], "feedback": qa["feedback"],
            "choices": [{"id": c["id"], "image": "/media/objects/images/" + c["image_filename"]} for c in qa["choices"]],
            "elapsed_ms": qa.get("total_ms", 0) + spent,
            "word_ms": rules["seconds"] * 1000, "spent_ms": spent, "hint": rules["hint"],
            "points_now": (2 if rules["double"] and not qa["show_word"] else 1),
        }
        if qa["show_word"]:
            payload["word"] = target["name_oc"]
        elif rules["blanks"]:
            payload["blanks"] = "".join(c if c in " '-’" else "_" for c in target["name_oc"])
        if qa["feedback"] is not None:
            payload["correct_id"] = target["id"]
            payload["answered_id"] = qa["answered"]
            payload["name_fr"] = target["name_fr"]
            payload["points"] = qa.get("points", 0)
            payload["image"] = "/media/objects/images/" + target["image_filename"] if target.get("image_filename") else None
        return payload

    # --- v1.94 : Ont es ? (jeu de la carte) ------------------------------------------------
    # La borne dit une phrase (« Aquí crompi lo pan. ») ; le viseur saute de
    # picto en picto (fleches), on valide le bon lieu. Une phrase
    # peut avoir plusieurs bonnes reponses (v1.99). La phrase
    # s'ecrit a la moitie du temps (indice) ; points doubles avant l'indice.

    def _carta_rules(self):
        get = lambda key, default: self._game_setting("carta", key, default)  # noqa: E731
        hint = bool(get("hint", True))
        start_text = bool(get("petits", False))
        return {"seconds": int(get("round_seconds", 20)), "hint": hint and not start_text, "start_text": start_text,
                "double": bool(get("double", True)) and hint and not start_text, "petits": start_text,
                "partners": bool(get("partners", True))}

    def start_carta(self):
        from managers import carta_manager
        with self.app.app_context():
            carta_manager.ensure_seeded()
            data = carta_manager.kiosk_data()
        questions, points = data["questions"], data["points"]
        need = carta_manager.MIN_PLAYABLE
        if len(questions) < need or len(points) < need:
            self.go_to_menu(notice=f"Ont es ? : cal almens {need} frasas amb lor lòc plaçat sus la carta "
                                   f"(ara : {len(questions)}). Admin : Ont es ? › Frasas.")
            return
        # v1.98 : une phrase sans enregistrement s'ecrit des le debut ("silent") ;
        # avec un enregistrement, le texte attend la moitie du temps.
        rounds = [dict(q, silent=not q["audio"])
                  for q in carta_manager.draw_questions(questions, int(self._game_setting("carta", "count", 8) or 0))]
        start = min(points, key=lambda p: (p["x"] - 0.5) ** 2 + (p["y"] - 0.5) ** 2)
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_CARTA
            self.carta = {"id": self._epoch, "map": data["map"], "points": points, "rounds": rounds, "index": -1,
                          "cursor": start["id"], "score": 0, "total_ms": 0, "rules": self._carta_rules(),
                          "found": 0, "aimed_at": 0.0}
        self._next_carta_round()

    def _next_carta_round(self):
        with self._lock:
            carta = self.carta
            if carta is None:
                return
            carta["index"] += 1
            finished = carta["index"] >= len(carta["rounds"])
            if finished:
                self.state = STATE_CARTA_FIN
            else:
                silent = carta["rounds"][carta["index"]]["silent"]
                carta.update(feedback=None, answered=None, show_text=carta["rules"]["start_text"] or silent,
                             q_started=time.monotonic(), replay=0, gain=0)
            rules, show_text = carta["rules"], carta.get("show_text")
        if finished:
            self._cancel_all_timers()
            self._prepare_record("carta", carta["score"], carta["total_ms"], f"{carta['score']} ponches")
            self._broadcast_state()
            self._start_fin_timer("_carta_fin_timer", CARTA_FIN_DISPLAY_SECONDS)
            return
        self._broadcast_state()
        if rules["hint"] and not show_text:
            self._start_epoch_timer("_carta_hint_timer", rules["seconds"] / 2, self._carta_show_text)
        self._start_epoch_timer("_carta_timeout_timer", rules["seconds"], self._carta_timeout)
        self._reset_idle_timer(CARTA_IDLE_SECONDS)

    def _carta_show_text(self):
        with self._lock:
            if self.state != STATE_CARTA or self.carta is None or self.carta["feedback"] is not None:
                return
            self.carta["show_text"] = True
        self._broadcast_state()

    def _carta_timeout(self):
        with self._lock:
            if self.state != STATE_CARTA or self.carta is None or self.carta["feedback"] is not None:
                return
        self._handle_carta_answer(timeout=True)

    def _carta_replay(self):
        with self._lock:
            if self.state != STATE_CARTA or self.carta is None:
                return
            self.carta["replay"] += 1
        self._broadcast_state()
        self._reset_idle_timer(CARTA_IDLE_SECONDS)

    def _move_carta_cursor(self, direction):
        """Le viseur saute vers le picto le plus proche dans la direction."""
        with self._lock:
            carta = self.carta
            if self.state != STATE_CARTA or carta is None or carta["feedback"] is not None:
                return
            target = carta_next_point(carta["points"], carta["cursor"], direction, carta["map"]["ratio"])
            if target is None or target == carta["cursor"]:
                return
            carta["cursor"] = target
        self._broadcast_state()
        self._reset_idle_timer(CARTA_IDLE_SECONDS)

    def select_carta(self, point_id, confirm=False):
        """Toucher / clic : sur un lieu, montre d'abord son nom (v1.99) ; sur le
        lieu deja choisi, ou sur « Aquí ! » (confirm), valide."""
        with self._dispatch_lock:
            with self._lock:
                carta = self.carta
                if self.state != STATE_CARTA or carta is None or carta["feedback"] is not None:
                    return False
                if point_id not in {p["id"] for p in carta["points"]}:
                    return False
                now = time.monotonic()
                answer = carta["cursor"] == point_id
                if answer and now - carta["aimed_at"] < CARTA_TOUCH_GUARD_SECONDS:
                    return False
                if not answer:
                    if confirm:   # l'etiquette a change de lieu entre-temps
                        return False
                    carta.update(cursor=point_id, aimed_at=now)
            if answer:
                self._handle_carta_answer()
            else:
                self._broadcast_state()
                self._reset_idle_timer(CARTA_IDLE_SECONDS)
            return True

    def _handle_carta_answer(self, timeout=False):
        with self._lock:
            carta = self.carta
            if self.state != STATE_CARTA or carta is None or carta["feedback"] is not None:
                return
            target = carta["rounds"][carta["index"]]
            chosen = None if timeout else next((p for p in carta["points"] if p["id"] == carta["cursor"]), None)
            correct = chosen is not None and chosen["id"] in target["places"]
            rules = carta["rules"]
            points = (2 if rules["double"] and not carta["show_text"] else 1) if correct else 0
            carta["feedback"] = "timeout" if timeout else ("correct" if correct else "wrong")
            carta["answered"] = chosen["id"] if chosen else None
            carta["gain"] = points
            carta["show_text"] = True
            carta["score"] += points
            carta["found"] += 1 if correct else 0
            _clock_stop_locked(carta)
            partner = correct and rules["partners"] and chosen.get("partner")
        self._cancel_idle_timer()
        for name in ("_carta_hint_timer", "_carta_timeout_timer"):
            timer = getattr(self, name, None)
            if timer:
                timer.cancel()
        self._broadcast_state()
        delay = CARTA_FEEDBACK_SECONDS + (CARTA_PARTNER_EXTRA_SECONDS if partner else 0)
        self._start_epoch_timer("_carta_feedback_timer", delay, self._next_carta_round)

    def _carta_payload(self, state):
        with self._lock:
            carta = dict(self.carta or {})
        if not carta:
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}
        total = len(carta["rounds"])
        rules = carta["rules"]
        # Points doubles « avant l'indice » : seulement si la phrase s'ecoute.
        max_score = sum(2 if rules["double"] and not r["silent"] else 1 for r in carta["rounds"])
        if state == STATE_CARTA_FIN:
            return {"state": state, "score": carta["score"], "total": total, "max_score": max_score,
                    "found": carta["found"]}
        target = carta["rounds"][carta["index"]]
        running = carta["feedback"] is None and carta.get("q_started") is not None
        spent = int((time.monotonic() - carta["q_started"]) * 1000) if running else 0
        payload = {
            "state": state, "id": carta["id"], "map": carta["map"], "points": carta["points"],
            "index": carta["index"], "total": total, "score": carta["score"], "max_score": max_score,
            "cursor": carta["cursor"], "feedback": carta["feedback"], "round_key": f"{carta['id']}-{carta['index']}",
            "audio": target["audio"], "silent": target["silent"], "replay": carta["replay"], "petits": rules["petits"],
            "elapsed_ms": carta.get("total_ms", 0) + spent, "round_ms": rules["seconds"] * 1000, "spent_ms": spent,
            "hint": rules["hint"], "points_now": 2 if rules["double"] and not carta["show_text"] else 1,
        }
        if carta["show_text"]:
            payload["text_oc"] = target["text_oc"]
            payload["text_fr"] = target["text_fr"]
        if carta["feedback"] is not None:
            good = [p for p in carta["points"] if p["id"] in target["places"]]
            answered = next((p for p in carta["points"] if p["id"] == carta["answered"]), None)
            shown = answered if carta["feedback"] == "correct" else good[0]
            n = len(good)
            payload.update(
                correct_ids=[p["id"] for p in good], answered_id=carta["answered"], gain=carta.get("gain", 0),
                shown_id=shown["id"], name_oc=shown["name_oc"], name_fr=shown["name_fr"],
                name_audio=shown["audio"], label=shown["label"], address=shown["address"],
                shop_audio=shown["name_audio"], photo=shown["photo"],
                partner=bool(rules["partners"] and shown["partner"] and carta["feedback"] == "correct"),
                logo=shown["logo"] if rules["partners"] else None,
                multi=(target["multi_text"] or "{n} responsas possiblas : totas son bonas !").replace("{n}", str(n)) if n > 1 else "",
                answered_name=answered["name_oc"] if answered and carta["feedback"] == "wrong" else None,
            )
        return payload

    # --- v1.8 : Escota occitan ------------------------------------------------------

    def open_escota(self):
        with self.app.app_context():
            items = escota_manager.kiosk_items()
        if not items:
            self.go_to_menu(notice="Escota occitan : pas encara de son ni de vidèo.")
            return
        rubrics = []
        for item in items:
            if item["rubric_id"] and all(r["id"] != item["rubric_id"] for r in rubrics):
                rubrics.append({"id": item["rubric_id"], "name": item["rubric"]})
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_ESCOTA
            self.escota = {"items": items, "rubrics": rubrics, "rubric_index": 0, "selected_index": 0,
                           "playing": None, "paused": False}
        self._broadcast_state()
        self._reset_idle_timer()

    def _escota_visible_locked(self):
        esc = self.escota
        if esc["rubric_index"] == 0:
            return esc["items"]
        rubric_id = esc["rubrics"][esc["rubric_index"] - 1]["id"]
        return [i for i in esc["items"] if i["rubric_id"] == rubric_id]

    def _move_escota(self, delta):
        with self._lock:
            if self.escota is None:
                return
            count = len(self._escota_visible_locked())
            self.escota["selected_index"] = (self.escota["selected_index"] + delta) % max(1, count)
        self._broadcast_state()
        self._reset_idle_timer()

    def _move_escota_rubric(self, delta):
        with self._lock:
            if self.escota is None or not self.escota["rubrics"]:
                return
            self.escota["rubric_index"] = (self.escota["rubric_index"] + delta) % (len(self.escota["rubrics"]) + 1)
            self.escota["selected_index"] = 0
        self._broadcast_state()
        self._reset_idle_timer()

    def select_escota(self, index):
        """Clic / toucher sur une carte (ou sur un filtre : rubric=...)."""
        with self._dispatch_lock:
            with self._lock:
                if self.state != STATE_ESCOTA or self.escota is None:
                    return
                if not 0 <= index < len(self._escota_visible_locked()):
                    return
                self.escota["selected_index"] = index
            self._play_escota()

    def select_escota_rubric(self, rubric_index):
        with self._dispatch_lock:
            with self._lock:
                if self.state != STATE_ESCOTA or self.escota is None:
                    return
                if not 0 <= rubric_index <= len(self.escota["rubrics"]):
                    return
                self.escota["rubric_index"] = rubric_index
                self.escota["selected_index"] = 0
            self._broadcast_state()
            self._reset_idle_timer()

    def _play_escota(self):
        with self._lock:
            if self.escota is None:
                return
            visible = self._escota_visible_locked()
            if not visible:
                return
            item = visible[min(self.escota["selected_index"], len(visible) - 1)]
            self._bump_epoch_locked()
            self.state = STATE_ESCOTA_PLAY
            self.escota["playing"] = item
            self.escota["paused"] = False
        # Pas de retour automatique au menu pendant la lecture.
        self._cancel_idle_timer()
        self._broadcast_state()

    def _escota_toggle_pause(self):
        with self._lock:
            if self.escota is None or self.escota.get("playing") is None:
                return
            self.escota["paused"] = paused = not self.escota["paused"]
        self._escota_control({"cmd": "pause" if paused else "play"})
        if paused:
            self._reset_idle_timer(ESCOTA_PAUSE_IDLE_SECONDS)
        else:
            self._cancel_idle_timer()

    def _escota_control(self, data):
        self.socketio.emit("escota_control", data, namespace="/kiosk")

    def _escota_back_to_list(self):
        with self._lock:
            if self.escota is None:
                return
            self._bump_epoch_locked()
            self.state = STATE_ESCOTA
            self.escota["playing"] = None
            self.escota["paused"] = False
        self._broadcast_state()
        self._reset_idle_timer()

    def escota_ended(self, item_id=None, duration=None):
        """Fin naturelle du son / de la video (signalee par l'ecran)."""
        with self._dispatch_lock:
            with self._lock:
                playing = (self.escota or {}).get("playing")
                if self.state != STATE_ESCOTA_PLAY or playing is None:
                    return
                if item_id is not None and playing["id"] != item_id:
                    return
            self._escota_back_to_list()

    def escota_failed(self, item_id=None):
        """v1.98 : fichier absent ou illisible (signale par l'ecran) -- retour
        a la liste avec un message, au lieu d'un lecteur bloque."""
        with self._dispatch_lock:
            with self._lock:
                playing = (self.escota or {}).get("playing")
                if self.state != STATE_ESCOTA_PLAY or playing is None:
                    return
                if item_id is not None and playing["id"] != item_id:
                    return
            logger.warning("Escota occitan : lecture impossible (%s)", playing.get("url"))
            self._escota_back_to_list()
            self.socketio.emit("sound_notice", {"text": f"« {playing['title']} » se pòt pas legir."}, namespace="/kiosk")

    def escota_set_paused(self, paused):
        """Pause / lecture depuis l'ecran (clic sur le lecteur)."""
        with self._dispatch_lock:
            with self._lock:
                if self.state != STATE_ESCOTA_PLAY or self.escota is None:
                    return
                if self.escota["paused"] == bool(paused):
                    return
            self._escota_toggle_pause()

    # --- Anar mai luènh -------------------------------------------------------

    def open_anar(self):
        with self.app.app_context():
            items = ressorsas_manager.kiosk_items()
        if not items:
            self.go_to_menu(notice="Anar mai luènh : pas encara de ressorsa.")
            return
        temas = []
        for item in items:
            if item["tema_id"] and all(t["id"] != item["tema_id"] for t in temas):
                temas.append({"id": item["tema_id"], "name": item["tema"], "name_fr": item["tema_fr"],
                              "icon": item["icon"]})
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_ANAR
            self.anar = {"items": items, "temas": temas, "tema_index": 0, "selected_index": 0, "visit": self._epoch}
        self._broadcast_state()
        self._reset_idle_timer()

    def _anar_visible_locked(self):
        anar = self.anar
        if not anar:
            return []
        if anar["tema_index"] == 0:
            return anar["items"]
        tema_id = anar["temas"][anar["tema_index"] - 1]["id"]
        return [i for i in anar["items"] if i["tema_id"] == tema_id]

    def _move_anar(self, delta, detail=False):
        with self._lock:
            if self.anar is None:
                return
            count = len(self._anar_visible_locked())
            self.anar["selected_index"] = (self.anar["selected_index"] + delta) % max(1, count)
            item = self._anar_visible_locked()[self.anar["selected_index"]] if detail and count else None
        if item:
            self._count_anar(item["id"], "vistas")
        self._broadcast_state()
        self._reset_idle_timer()

    def _move_anar_tema(self, delta):
        with self._lock:
            if self.anar is None or not self.anar["temas"]:
                return
            self.anar["tema_index"] = (self.anar["tema_index"] + delta) % (len(self.anar["temas"]) + 1)
            self.anar["selected_index"] = 0
        self._broadcast_state()
        self._reset_idle_timer()

    def select_anar(self, index):
        """Clic / toucher sur une carte : ouvre sa fiche."""
        with self._dispatch_lock:
            with self._lock:
                if self.state not in (STATE_ANAR, STATE_ANAR_DETAIL) or self.anar is None:
                    return
                if not 0 <= index < len(self._anar_visible_locked()):
                    return
                self.anar["selected_index"] = index
            self._open_anar_detail()

    def select_anar_tema(self, tema_index):
        with self._dispatch_lock:
            with self._lock:
                if self.state != STATE_ANAR or self.anar is None:
                    return
                if not 0 <= tema_index <= len(self.anar["temas"]):
                    return
                self.anar["tema_index"] = tema_index
                self.anar["selected_index"] = 0
            self._broadcast_state()
            self._reset_idle_timer()

    def anar_back(self):
        """Bouton « Tornar a la lista » de la fiche (souris, toucher)."""
        with self._dispatch_lock:
            if self.state == STATE_ANAR_DETAIL:
                self._anar_back_to_list()

    def _open_anar_detail(self):
        with self._lock:
            if self.anar is None:
                return
            visible = self._anar_visible_locked()
            if not visible:
                return
            item = visible[min(self.anar["selected_index"], len(visible) - 1)]
            self._bump_epoch_locked()
            self.state = STATE_ANAR_DETAIL
        self._count_anar(item["id"], "vistas")
        self._broadcast_state()
        # le temps de scanner le QR code avec son telephone
        self._reset_idle_timer(max(90, self.ui.get("return_seconds") or config.IDLE_TIMEOUT_SECONDS))

    def _anar_back_to_list(self):
        with self._lock:
            if self.anar is None:
                return
            self._bump_epoch_locked()
            self.state = STATE_ANAR
        self._broadcast_state()
        self._reset_idle_timer()

    def anar_clic(self, item_id):
        """Lien « Dobrir lo site » ouvert (site en ligne, demo)."""
        with self._lock:
            known = any(i["id"] == item_id for i in (self.anar or {}).get("items", []))
        if known:
            self._count_anar(item_id, "clics")

    def _count_anar(self, item_id, what):
        try:
            with self.app.app_context():
                ressorsas_manager.count(item_id, what)
        except Exception:  # un compteur ne doit jamais bloquer l'ecran
            logger.exception("Anar mai luènh : compteur %s", what)

    def _anar_payload(self, state):
        with self._lock:
            anar = dict(self.anar or {})
            visible = self._anar_visible_locked() if self.anar else []
        if not anar:
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}
        selected = min(anar["selected_index"], max(0, len(visible) - 1))
        payload = {
            "state": state,
            "temas": [{"id": 0, "name": "Tot", "name_fr": "Tout", "icon": None, "count": len(anar["items"])}]
            + [dict(t, count=sum(1 for i in anar["items"] if i["tema_id"] == t["id"])) for t in anar["temas"]],
            "tema_index": anar["tema_index"],
            "items": visible,
            "selected_index": selected,
            "links": bool(config.WEB_MODE or config.DEMO_MODE),
        }
        if state == STATE_ANAR_DETAIL and visible:
            payload["item"] = visible[selected]
        return payload

    def _escota_payload(self, state):
        with self._lock:
            esc = dict(self.escota or {})
            visible = self._escota_visible_locked() if self.escota else []
        if not esc:
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}
        payload = {
            "state": state,
            "rubrics": [{"id": 0, "name": "Tot"}] + esc["rubrics"],
            "rubric_index": esc["rubric_index"],
            "items": visible,
            "selected_index": min(esc["selected_index"], max(0, len(visible) - 1)),
        }
        if state == STATE_ESCOTA_PLAY:
            payload["playing"] = esc["playing"]
            payload["paused"] = esc["paused"]
        return payload

    # --- v1.8 : recòrds --------------------------------------------------------

    def _records_enabled(self, board):
        game = records_manager.BOARD_SETTING.get(board, "")
        event = self.event
        if event and event["records"]:
            # v1.92 : pendant un evenement a recòrds, les jeux proposes en ont
            return game in event["games"]
        return bool(self._game_setting(game, "records", False))

    def _event_records_id(self):
        event = self.event
        return event["id"] if event and event["records"] else None

    def _prepare_record(self, board, score, total_ms, score_text, player=None):
        """A la fin d'une partie : si le score entre au top 10 du jour, la
        borne demandera les initiales (apres l'ecran de fin)."""
        pending = None
        if self._records_enabled(board):
            with self.app.app_context():
                rank = records_manager.qualifies(board, score, total_ms, self._event_records_id())
            if rank:
                pending = {"board": board, "score": int(score), "total_ms": int(total_ms or 0),
                           "score_text": score_text, "player": player, "event_id": self._event_records_id(), **rank}
        with self._lock:
            self.pending_record = pending

    def _after_fin(self):
        """Fin de l'ecran de fin : initiales si recòrd, sinon menu."""
        with self._lock:
            pending = self.pending_record
        if not pending:
            self.go_to_menu()
            return
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_INITIALS
            self.initials = {"letters": [None, None, None, None], "pos": 0, **pending}
            self.pending_record = None
        self._broadcast_state()
        self._reset_idle_timer(INITIALS_IDLE_SECONDS)

    def _change_initial(self, delta):
        alphabet = records_manager.ALPHABET
        with self._lock:
            if self.state != STATE_INITIALS or self.initials is None:
                return
            letters, pos = self.initials["letters"], self.initials["pos"]
            # None = case vide (« · »), puis A..Z
            current = -1 if letters[pos] is None else alphabet.index(letters[pos])
            nxt = (current + 1 + delta) % (len(alphabet) + 1) - 1
            letters[pos] = None if nxt < 0 else alphabet[nxt]
        self._broadcast_state()
        self._reset_idle_timer(INITIALS_IDLE_SECONDS)

    def _move_initial(self, delta):
        with self._lock:
            if self.state != STATE_INITIALS or self.initials is None:
                return
            self.initials["pos"] = (self.initials["pos"] + delta) % 4
        self._broadcast_state()
        self._reset_idle_timer(INITIALS_IDLE_SECONDS)

    def set_initials_text(self, text):
        """Clavier (demo) : saisie directe des lettres."""
        with self._lock:
            if self.state != STATE_INITIALS or self.initials is None:
                return
            letters = [c for c in str(text).upper() if c in records_manager.ALPHABET][:4]
            self.initials["letters"] = letters + [None] * (4 - len(letters))
            self.initials["pos"] = min(len(letters), 3)
        self._broadcast_state()

    def _skip_initials(self):
        """« 2 : passar » -- le score n'apparait pas au tableau."""
        with self._lock:
            if self.state != STATE_INITIALS:
                return
            self.initials = None
        self.go_to_menu()

    def _save_initials(self):
        with self._lock:
            if self.state != STATE_INITIALS or self.initials is None:
                return
            entry = dict(self.initials)
        initials = "".join(l for l in entry["letters"] if l)
        with self.app.app_context():
            score_id = records_manager.add(entry["board"], initials, entry["score"], entry["total_ms"],
                                           entry["score_text"], entry.get("event_id"))
        self.open_records(entry["board"], highlight=score_id)

    def _record_boards(self):
        return [key for key, _, _ in records_manager.BOARDS if self._records_enabled(key)]

    def open_records(self, board=None, highlight=None):
        boards = self._record_boards()
        if not boards:
            self.go_to_menu(notice="Los recòrds son pas activats.")
            return
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_RECORDS
            self.initials = None
            self.records_view = {"boards": boards, "index": boards.index(board) if board in boards else 0,
                                 "scope": "day", "highlight": highlight}
        self._broadcast_state()
        self._reset_idle_timer(RECORDS_DISPLAY_SECONDS)

    def _move_records_board(self, delta):
        with self._lock:
            if self.records_view is None:
                return
            view = self.records_view
            view["index"] = (view["index"] + delta) % len(view["boards"])
        self._broadcast_state()
        self._reset_idle_timer(RECORDS_DISPLAY_SECONDS)

    def _diaporama_records(self):
        """v1.8 : diapositives « Los melhors del jorn » (option par jeu)."""
        slides = []
        event_id = self._event_records_id()
        for board in self._record_boards():
            if event_id:
                if not self.event.get("records_diapo"):
                    continue
            elif not self._game_setting(records_manager.BOARD_SETTING[board], "records_diapo", False):
                continue
            with self.app.app_context():
                rows = (records_manager.top(board, "event", limit=5, event_id=event_id) if event_id
                        else records_manager.top(board, "day", limit=5))
            if rows:
                slides.append({"label": records_manager.BOARD_LABELS[board],
                               "title": ("Los melhors · " + self.event["name"]) if event_id else None,
                               "rows": [{k: r[k] for k in ("rank", "initials", "score_text")} for r in rows]})
        return slides

    def _diaporama_partners(self):
        """v1.94 : diapositive « Mercé a nòstres partenaris » (Ont es ?)."""
        if not self._game_setting("carta", "partners_diapo", False):
            return []
        from managers import carta_manager
        try:
            with self.app.app_context():
                return carta_manager.partners()
        except Exception:  # noqa: BLE001 -- la veille ne doit jamais tomber
            logger.exception("Partenaires Ont es ? illisibles")
            return []

    def _records_payload(self):
        with self._lock:
            view = dict(self.records_view or {})
        if not view:
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}
        board = view["boards"][view["index"]]
        event_id = self._event_records_id()
        with self.app.app_context():
            day = (records_manager.top(board, "event", event_id=event_id) if event_id
                   else records_manager.top(board, "day"))
            ever = records_manager.top(board, "all")
        keep = ("id", "rank", "initials", "score_text", "time_text")
        return {
            "state": STATE_RECORDS,
            "boards": [{"key": b, "label": records_manager.BOARD_LABELS[b]} for b in view["boards"]],
            "index": view["index"], "scope": view["scope"], "highlight": view.get("highlight"),
            "day": [{k: r[k] for k in keep} for r in day], "all": [{k: r[k] for k in keep} for r in ever],
            # v1.92 : « Uèi » devient le nom de l'evenement
            "first_label": self.event["name"] if event_id else "Uèi",
        }

    def _initials_payload(self):
        with self._lock:
            entry = dict(self.initials or {})
        if not entry:
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}
        return {
            "state": STATE_INITIALS, "letters": entry["letters"], "pos": entry["pos"],
            "board_label": records_manager.BOARD_LABELS.get(entry["board"], ""), "score_text": entry["score_text"],
            "day_rank": entry["day_rank"], "all_rank": entry["all_rank"], "player": entry.get("player"),
        }

    # --- transitions d'etat ---------------------------------------------------

    def go_to_veille(self, idle_seconds=0):
        # v1.5 : idle_seconds = inactivite qui a declenche la veille (veille
        # automatique), pour ne pas la compter dans les statistiques.
        self._veille_reason_idle = idle_seconds
        self._cancel_all_timers()
        self._leave_external()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_VEILLE
            self.current_object = None
            self.troba = None
            self.vertadier = None
            self.duel = None
            self.memoria = None
            self.memoria_choice = None
            self.quiz = None
        self._broadcast_state()
        self._flush_reload()

    def go_to_menu(self, notice=None):
        self._cancel_all_timers()
        self._leave_external()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_MENU
            self.menu_index = 0
            self.menu_notice = notice
            self.current_object = None
            self.troba = None
            self.vertadier = None
            self.duel = None
            self.memoria = None
            self.memoria_choice = None
            self.quiz = None
            self.quiz_players = None
            self.pending_record = None
            self.initials = None
            self.records_view = None
            self.escota = None
            self.anar = None
            self.golut = None
            self.qa = None
            self.carta = None
        self._broadcast_state()
        self._flush_reload()
        # Pas de minuteur d'inactivite ici : le menu EST l'ecran d'accueil,
        # rien ne doit en faire sortir tout seul (voir docstring).

    def open_diaporama(self):
        """Icone « Cadre fotó » du menu, cliquee (souris / ecran tactile).
        v1.31 : plus de bouton de manette dedie au diaporama (action
        "start_idle" retiree) ; depuis le menu, l'icone reste selectionnable
        comme les tuiles."""
        with self._dispatch_lock:
            with self._lock:
                if self.state != STATE_MENU:
                    return
            self.go_to_veille()

    # --- Jeux caches (v1.3) ------------------------------------------------------

    def start_pinned(self, activity):
        """v1.8 : tuile d'un jeu epingle -- lance directement le jeu retro (sans
        passer par le centre de jòcs) ou aprene, avec la duree maximale reglee."""
        from managers import hidden_games, rom_manager
        if activity.get("kind") == "aprene":
            token = hidden_games.start_aprene(self.app)
        else:
            with self.app.app_context():
                rom = rom_manager.get_rom(activity["rom_id"])
            if rom is None or not rom["active"]:
                self.reload_settings(broadcast=False)
                self.go_to_menu(notice="Aquel jòc es pas mai disponible.")
                return
            token = self.start_external("jocs", rom["title"], hidden_games.JocsHandler(),
                                        rom_id=rom["id"], pinned=True)
        minutes = (getattr(self, "arcade_settings", None) or {}).get("max_minutes") or 0
        if minutes:
            self._arm_arcade_limit(token, minutes * 60)

    def _arm_arcade_limit(self, token, seconds):
        warn = max(0, seconds - ARCADE_WARNING_SECONDS)
        self._start_epoch_timer("_arcade_warn_timer", warn,
                                lambda: self.update_external(token, warning="Encara una minuta !"))
        self._start_epoch_timer("_arcade_stop_timer", seconds,
                                lambda: self.stop_external(token, notice="Temps de jòc acabat ! Torna mai tard."))

    def start_external(self, kind, title, handler, step=None, **extra):
        """Passe la borne en STATE_EXTERNE pour un jeu cache. Renvoie un jeton
        a passer a update_external() : une mise a jour arrivee apres la fin
        de ce jeu (ou le lancement d'un autre) est ignoree."""
        with self._dispatch_lock:
            self._cancel_all_timers()
            self._leave_external()
            with self._lock:
                self._bump_epoch_locked()
                token = self._epoch
                self.state = STATE_EXTERNE
                self.external = {"kind": kind, "title": title, "step": step, "error": None, **extra}
                self._external_handler = handler
                self.current_object = None
                self.troba = self.vertadier = self.duel = self.memoria = self.memoria_choice = self.quiz = None
            self._broadcast_state()
            return token

    def update_external(self, token, **fields):
        """Met a jour l'ecran du jeu cache (etape, erreur). Sans effet si ce
        jeu n'est plus en cours."""
        with self._lock:
            if self.state != STATE_EXTERNE or self._epoch != token or self.external is None:
                return False
            self.external.update(fields)
        self._broadcast_state()
        return True

    def stop_external(self, token=None, notice=None):
        """Fin du jeu cache (Echap, bouton Arreter de l'admin, erreur) :
        retour au menu de la borne. `token` : ne stoppe que ce jeu-la."""
        with self._dispatch_lock:
            with self._lock:
                if self.state != STATE_EXTERNE or (token is not None and self._epoch != token):
                    return False
            self.go_to_menu(notice=notice)
            return True

    def schedule_external_stop(self, token, seconds, notice=None):
        """Retour automatique au menu (ex. 10 s apres une erreur affichee)."""
        self._start_epoch_timer("_idle_timer", seconds, lambda: self.stop_external(token, notice))

    def external_status(self):
        with self._lock:
            if self.state != STATE_EXTERNE or self.external is None:
                return None
            return dict(self.external)

    def _leave_external(self):
        """Quitte proprement un jeu cache en cours (appele a chaque changement
        d'ecran) : le handler ramene le navigateur sur la borne, etc."""
        with self._lock:
            handler = self._external_handler
            self._external_handler = None
            self.external = None
        if handler is not None:
            try:
                handler.on_stopped()
            except Exception:
                logger.exception("Erreur a l'arret du jeu cache")

    def _move_menu_selection(self, delta):
        with self._lock:
            if self.state != STATE_MENU:
                return
            # v0.8 : +2 slots de navigation (icones "Cadre fotó" puis Admin),
            # apres la derniere tuile de jeu -- voir MENU_EXTRA_ICONS/docstring.
            # v1.5 : jeux et icones affiches selon Configuracion.
            slot_count = len(self.menu_activities) + len(self.menu_extras)
            self.menu_index = (self.menu_index + delta) % slot_count
        self._broadcast_state()

    def _move_menu_row(self, direction):
        """v1.5 : deplacement vertical dans la grille du menu. Depuis la 1re
        rangee, « haut » mene aux icones du haut ; depuis les icones, « bas »
        revient a la 1re tuile."""
        with self._lock:
            if self.state != STATE_MENU:
                return
            tiles, cols = len(self.menu_activities), max(1, self.menu_columns)
            index = self.menu_index
            if index >= tiles:                      # sur une icone du haut
                target = 0 if direction > 0 and tiles else index
            elif direction < 0:
                target = index - cols if index >= cols else (tiles if self.menu_extras else index)
            else:
                last_row_start = ((tiles - 1) // cols) * cols
                if index + cols < tiles:
                    target = index + cols
                elif index < last_row_start:        # rangee du dessous incomplete
                    target = tiles - 1
                else:
                    target = index
            if target == index:
                return
            self.menu_index = target
        self._broadcast_state()

    def set_menu_columns(self, columns):
        """v1.5 : nombre de colonnes reellement affichees par l'ecran de la
        borne (il depend du modele d'interface et de la taille de l'ecran)."""
        try:
            columns = int(columns)
        except (TypeError, ValueError):
            return
        if 1 <= columns <= 12:
            with self._lock:
                self.menu_columns = columns

    def _arcade_tiles(self, arcade):
        """v1.8 : tuiles des jeux epingles (Jòcs amagats), apres les jeux."""
        from managers import hidden_games, rom_manager
        tiles = []
        if not config.DEMO_MODE:
            roms = {r["id"]: r for r in rom_manager.list_roms(only_active=True) if r["system"] in rom_manager.SYSTEMS}
            for rom_id in arcade["roms"]:
                rom = roms.get(rom_id)
                if rom is not None:
                    tiles.append({"id": f"rom_{rom_id}", "kind": "rom", "rom_id": rom_id, "icon": "arcade",
                                  "label_oc": rom["title"], "label_fr": rom_manager.SYSTEMS[rom["system"]]["label"],
                                  "cover": f"/jocs/jaquette/{rom['cover_filename']}" if rom["cover_filename"] else None})
        aprene = hidden_games.get_aprene_settings()
        if arcade["aprene"] and aprene["login"] and aprene["password"]:
            tiles.append({"id": "aprene", "kind": "aprene", "icon": "arcade", "label_oc": "aprene",
                          "label_fr": "Competicion en linha"})
        return tiles

    def reload_settings(self, broadcast=True):
        """v1.5 : relit Configuracion (jeux proposes, interface, veille)."""
        from managers import event_manager, settings_manager
        with self.app.app_context():
            ui = settings_manager.get_ui_settings()
            diaporama = settings_manager.get_diaporama_settings()
            games = settings_manager.get_game_settings()
            arcade = settings_manager.get_arcade_settings()
            arcade_tiles = self._arcade_tiles(arcade)
            try:
                event = event_manager.active()
            except Exception:  # base ancienne ou abimee : pas d'evenement
                logger.exception("Lecture de l'evenement en cours impossible")
                event = None
        by_id = {a["id"]: a for a in MENU_ACTIVITIES}
        activities = [by_id[g] for g in ui["order"] if g in by_id and g not in ui["hidden"]] + arcade_tiles
        if event:
            # v1.92 : seulement les jeux de l'evenement, le jeu mis en avant en premier
            allowed = set(event["games"])
            activities = [a for a in activities
                          if (a["id"] in allowed) or (a.get("kind") in ("rom", "aprene") and "arcade" in allowed)]
            featured = event.get("featured")
            activities.sort(key=lambda a: 0 if a["id"] == featured else 1)
            activities = [dict(a, featured=True) if a["id"] == featured else a for a in activities]
        extras = [icon for icon, key in (("diaporama", "show_diapo_icon"), ("admin", "show_admin_icon")) if ui[key]]
        # v1.8 : icone trophee des recòrds, si au moins un jeu les active
        # (v1.92 : toujours la pendant un evenement a recòrds)
        if any(games.get(g, {}).get("records") for g in settings_manager.RECORD_GAMES) or (
                event and event["records"] and set(event["games"]) & set(settings_manager.RECORD_GAMES)):
            extras.insert(0, "records")
        with self._lock:
            self.event = event
            self._event_signature = self._signature_of(event)
            self.ui = ui
            self.diaporama_settings = diaporama
            self.game_settings = games
            self.arcade_settings = arcade
            self.menu_activities = activities
            self.menu_extras = extras
            if ui["columns"] != "auto":
                self.menu_columns = int(ui["columns"])
            self.menu_index = min(self.menu_index, max(0, len(activities) + len(extras) - 1))
        if broadcast and self.state == STATE_MENU:
            self._broadcast_state()

    def _select_menu_activity(self):
        with self._lock:
            index = self.menu_index
            activities, extras = list(self.menu_activities), list(self.menu_extras)
        if index >= len(activities):
            if index - len(activities) >= len(extras):
                return
            icon = extras[index - len(activities)]
            if icon == "diaporama":
                # Icone "Cadre fotó" (v0.8, ex-tuile) : bascule directement
                # sur la veille/diaporama, exactement comme l'ancienne tuile
                # (v1.31 : plus de bouton Start dedie, voir open_diaporama).
                self.go_to_veille()
            elif icon == "records":
                self.open_records()
            elif icon == "admin":
                # Icone Admin : pas un jeu, pas de changement d'etat -- un seul
                # evenement ponctuel pour que kiosk.js redirige vers /admin
                # (meme principe que le raccourci clavier Ctrl+Alt+A).
                self.socketio.emit("open_admin", {}, namespace="/kiosk")
            return

        activity = activities[index]
        activity_id = activity["id"]
        if activity.get("kind") in ("rom", "aprene"):
            self.start_pinned(activity)
            return
        if activity_id == "troba_objecte":
            self.start_troba()
        elif activity_id == "vertadier":
            self.start_vertadier()
        elif activity_id == "duel_occitan":
            self.start_duel()
        elif activity_id == "memoria":
            # v0.9 : n'ouvre plus directement la partie -- passe d'abord par
            # l'ecran de choix "Quantas cartas ?" (voir _open_memoria_choice).
            self._open_memoria_choice("memoria")
        elif activity_id == "memoria_vilatge":
            self._open_memoria_choice("memoria_vilatge")
        elif activity_id == "quiz_calandreta":
            self._open_quiz_players()
        elif activity_id == "escota_occitan":
            self.open_escota()
        elif activity_id == "anar_mai_luenh":
            self.open_anar()
        elif activity_id == "calandreta_golut":
            self.start_golut()
        elif activity_id == "que_ausisses":
            self.start_qa()
        elif activity_id == "carta":
            self.start_carta()

    def _open_quiz_players(self):
        """v1.8 : tuile Quiz -- 1 jogador (Quiz) ou 2 jogadors (Duèl)."""
        self._cancel_all_timers()
        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_QUIZ_PLAYERS
            self.quiz_players = {"selected_index": 0}
        self._broadcast_state()
        self._reset_idle_timer(config.MEMORIA_CHOICE_IDLE_SECONDS)

    # --- Tròba l'objècte -------------------------------------------------------

    def _game_setting(self, game_id, key, default):
        """v1.8 : reglage d'un jeu (Configuracion > Jòcs), lu par reload_settings.
        v1.92 : un evenement en cours peut en changer certains (duree, nombre...)."""
        event = getattr(self, "event", None)
        if event:
            override = (event.get("overrides") or {}).get(game_id, {})
            if key in override:
                return override[key]
        return (getattr(self, "game_settings", None) or {}).get(game_id, {}).get(key, default)

    # --- v1.92 : evenements ------------------------------------------------------

    @staticmethod
    def _signature_of(event):
        """Ce qui, en changeant, oblige a relire les reglages (et a recharger
        l'ecran si le theme change)."""
        if not event:
            return None
        return (event["id"], event.get("theme") or "", json.dumps(event, sort_keys=True, default=str))

    def current_theme(self, base_theme):
        event = self.event
        return (event or {}).get("theme") or base_theme

    def refresh_event(self):
        """Relit l'evenement en cours ; s'il a change (debut, fin, fiche
        modifiee) : reglages relus, ecran mis a jour -- recharge si le theme
        de la borne change. Appele toutes les 20 s et par l'admin."""
        from managers import event_manager
        with self.app.app_context():
            try:
                event = event_manager.active()
            except Exception:
                logger.exception("Lecture de l'evenement en cours impossible")
                return
        signature = self._signature_of(event)
        if signature == self._event_signature:
            return
        old_theme = (self.event or {}).get("theme") or ""
        self.reload_settings(broadcast=False)
        if ((event or {}).get("theme") or "") != old_theme:
            # v1.98 : jamais en pleine partie (elle repartirait de zero) --
            # le nouveau theme attend le retour au menu ou a la veille.
            self._reload_pending = True
        with self._lock:
            state = self.state
        if state in (STATE_MENU, STATE_VEILLE, STATE_RECORDS):
            if state == STATE_MENU:
                self.go_to_menu()
            else:
                self._broadcast_state()
                self._flush_reload()

    def _flush_reload(self):
        """Recharge l'ecran de la borne si le theme a change entre-temps."""
        with self._lock:
            pending, self._reload_pending = self._reload_pending, False
        if pending:
            self.socketio.emit("reload_page", {}, namespace="/kiosk")

    def _start_event_watch(self):
        if getattr(config, "EVENT_WATCH_SECONDS", 20) <= 0:
            return

        def loop():
            while True:
                time.sleep(getattr(config, "EVENT_WATCH_SECONDS", 20))
                try:
                    self.refresh_event()
                except Exception:
                    logger.exception("Surveillance des evenements")

        threading.Thread(target=loop, name="maleta-eveniments", daemon=True).start()

    def _event_payload(self):
        event = self.event
        if not event:
            return None
        from managers import event_manager
        return {"id": event["id"], "name": event["name"], "subtitle": event.get("subtitle") or "",
                "dates": event_manager.date_label(event), "banner": bool(event["banner"]),
                "text": event.get("banner_text") or "", "color": event["banner_color"],
                "fin_text": event.get("fin_text") or "",
                "logo": f"/media/branding/{event['logo_filename']}" if event.get("logo_filename") else None}

    def start_troba(self):
        self._cancel_all_timers()
        with self.app.app_context():
            eligible = [dict(o) for o in object_manager.list_objects_with_tag(only_active=True)]
            # v1.8 : seulement les objets de certaines etiquettes
            eligible = self._objects_for_labels(eligible, "troba_objecte")

        if not eligible:
            # Pas d'objet tague : rien a demander. On le signale via
            # menu_notice plutot que de planter ou d'ouvrir un ecran vide.
            self.go_to_menu(notice="Pas assez d'objets tagués pour jouer à Tròba l'objècte.")
            return

        random.shuffle(eligible)
        count = self._game_setting("troba_objecte", "count", config.TROBA_ROUND_WORD_COUNT)
        words = eligible[:count] if count else eligible  # 0 = tous

        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_TROBA
            self.troba = {"words": words, "index": 0, "score": 0, "feedback": None}
        self._broadcast_state()
        self._start_troba_word_timer()

    def _troba_seconds(self):
        return self._game_setting("troba_objecte", "seconds", config.TROBA_SECONDS_PER_WORD)

    def _start_troba_word_timer(self):
        self._cancel_troba_word_timer()
        seconds = self._troba_seconds()
        with self._lock:
            # v1.98 : l'indice deja donne reste (meme mot, nouvel essai) ; il
            # s'efface au mot suivant, voir _advance_troba.
            hint_given = bool((self.troba or {}).get("hint"))
            if seconds:
                _arm_deadline_locked(self.troba, seconds)
            elif self.troba is not None:
                self.troba["q_started"] = time.monotonic()
        if seconds:
            self._start_epoch_timer("_troba_word_timer", seconds, self._on_troba_timeout)
        else:
            # v1.98 : sans limite de temps, une partie abandonnee revient au menu
            self._reset_idle_timer(TROBA_IDLE_SECONDS)
        if self._game_setting("troba_objecte", "hint", False) and not hint_given:
            # v1.8 : indice (1re lettre du mot francais) a la moitie du temps ;
            # sans limite de temps, au bout de 30 s.
            self._start_epoch_timer("_troba_hint_timer", seconds / 2 if seconds else 30, self._on_troba_hint)

    def _on_troba_hint(self):
        with self._lock:
            if self.state != STATE_TROBA or self.troba is None or self.troba["feedback"] is not None:
                return
            self.troba["hint"] = True
        self._broadcast_state()

    def _on_troba_timeout(self):
        with self._lock:
            if self.state != STATE_TROBA or self.troba is None or self.troba["feedback"] is not None:
                return
            self.troba["feedback"] = "timeout"
            _clock_stop_locked(self.troba)
        self._broadcast_state()
        # v1.03 (revue de code) : temps ecoule = on passe au mot SUIVANT
        # (l'image de l'objet attendu est revelee pendant le retour visuel,
        # l'enfant apprend quand meme la reponse). Avant, le meme mot etait
        # repose indefiniment : si personne ne jouait, la manche ne se
        # terminait jamais et la borne restait bloquee sur Tròba l'objècte
        # (aucun retour automatique a l'accueil). Une MAUVAISE reponse, elle,
        # relance toujours le meme mot (il faut finir par trouver l'objet).
        self._schedule_troba_feedback_end(advance=True)

    def _skip_troba_word(self):
        """v1.5 : bouton « passer cet objet » -- comme un temps ecoule :
        l'objet attendu est revele, puis on passe au suivant."""
        if not self._game_setting("troba_objecte", "skip", True):
            return  # v1.8 : bouton « passer » desactive dans Configuracion
        with self._lock:
            if self.state != STATE_TROBA or self.troba is None or self.troba["feedback"] is not None:
                return
            self.troba["feedback"] = "skipped"
            _clock_stop_locked(self.troba)
        self._cancel_troba_word_timer()
        self._broadcast_state()
        self._schedule_troba_feedback_end(advance=True)

    def _handle_troba_answer(self, scanned_object):
        with self._lock:
            if self.state != STATE_TROBA or self.troba is None or self.troba["feedback"] is not None:
                # deja en cours de retour visuel (correct/faux) : on ignore
                # les scans suivants jusqu'au mot suivant, pour eviter de
                # sauter plusieurs mots d'un coup sur un double scan.
                return
            target = self.troba["words"][self.troba["index"]]
            correct = scanned_object["id"] == target["id"]
            self.troba["feedback"] = "correct" if correct else "wrong"
            _clock_stop_locked(self.troba)
            if correct:
                self.troba["score"] += 1
        self._cancel_troba_word_timer()
        self._broadcast_state()
        self._schedule_troba_feedback_end(advance=correct)

    def _schedule_troba_feedback_end(self, advance):
        """advance=True : bonne reponse ou temps ecoule -> mot suivant.
        advance=False : mauvaise reponse -> meme mot, nouvelle tentative."""
        self._cancel_troba_feedback_timer()
        self._start_epoch_timer(
            "_troba_feedback_timer",
            config.TROBA_FEEDBACK_SECONDS,
            lambda: self._after_troba_feedback(advance),
        )

    def _after_troba_feedback(self, advance):
        with self._lock:
            if self.state != STATE_TROBA or self.troba is None:
                return
            if not advance:
                self.troba["feedback"] = None
                self.troba["deadline"] = None  # le minuteur repart de zero (voir _start_troba_word_timer)
        if advance:
            self._advance_troba()
        else:
            self._broadcast_state()
            self._start_troba_word_timer()

    def _advance_troba(self):
        with self._lock:
            if self.troba is None:
                return
            self.troba["index"] += 1
            self.troba["feedback"] = None
            self.troba["hint"] = False
            finished = self.troba["index"] >= len(self.troba["words"])
            if finished:
                self.state = STATE_TROBA_FIN

        if finished:
            self._cancel_idle_timer()
            with self._lock:
                t = self.troba
            self._prepare_record("troba_objecte", t["score"], t.get("total_ms", 0), f"{t['score']}/{len(t['words'])}")
            self._broadcast_state()
            # Retour a l'accueil (menu), pas a la veille -- voir docstring.
            self._start_fin_timer("_troba_fin_timer", config.TROBA_FIN_DISPLAY_SECONDS)
        else:
            self._broadcast_state()
            self._start_troba_word_timer()

    # --- Ven de l'occitan ----------------------------------------------------
    #
    # Contrairement a Tròba l'objècte (ou une mauvaise reponse relance le meme
    # mot -- il faut bien finir par trouver le bon objet), Ven de l'occitan
    # est un quiz classique : correct, faux ou temps ecoule affichent tous les
    # trois un retour (avec l'explication du mot) puis avancent au mot suivant
    # -- on ne repose jamais la meme question deux fois dans la meme manche.

    def start_vertadier(self):
        self._cancel_all_timers()
        with self.app.app_context():
            eligible = [dict(w) for w in vertadier_manager.list_words(only_active=True)]

        if not eligible:
            # Pas encore de mots saisis depuis l'admin : on le signale via
            # menu_notice plutot que de planter ou d'ouvrir un ecran vide
            # (meme principe que Tròba l'objècte sans objet tague).
            self.go_to_menu(notice="Pas encara de mots per « Ven de l'occitan ? ».")
            return

        random.shuffle(eligible)
        words = eligible[: self._game_setting("vertadier", "count", config.VERTADIER_ROUND_WORD_COUNT)]

        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_VERTADIER
            self.vertadier = {"words": words, "index": 0, "score": 0, "feedback": None}
        self._broadcast_state()
        self._start_vertadier_word_timer()

    def _start_vertadier_word_timer(self):
        self._cancel_vertadier_word_timer()
        with self._lock:
            _arm_deadline_locked(self.vertadier, self._game_setting("vertadier", "seconds", config.VERTADIER_SECONDS_PER_WORD))
        self._start_epoch_timer(
            "_vertadier_word_timer", self._game_setting("vertadier", "seconds", config.VERTADIER_SECONDS_PER_WORD), self._on_vertadier_timeout
        )

    def _on_vertadier_timeout(self):
        with self._lock:
            if self.state != STATE_VERTADIER or self.vertadier is None or self.vertadier["feedback"] is not None:
                return
            self.vertadier["feedback"] = "timeout"
            _clock_stop_locked(self.vertadier)
        self._broadcast_state()
        self._schedule_vertadier_feedback_end()

    def _handle_vertadier_answer(self, answered_occitan):
        with self._lock:
            if self.state != STATE_VERTADIER or self.vertadier is None or self.vertadier["feedback"] is not None:
                # deja en cours de retour visuel : on ignore les appuis
                # suivants jusqu'au mot suivant (meme garde-fou que Tròba).
                return
            target = self.vertadier["words"][self.vertadier["index"]]
            correct = bool(target["is_occitan"]) == answered_occitan
            self.vertadier["feedback"] = "correct" if correct else "wrong"
            _clock_stop_locked(self.vertadier)
            if correct:
                self.vertadier["score"] += 1
        self._cancel_vertadier_word_timer()
        self._broadcast_state()
        self._schedule_vertadier_feedback_end()

    def _schedule_vertadier_feedback_end(self):
        self._cancel_vertadier_feedback_timer()
        self._start_epoch_timer(
            "_vertadier_feedback_timer", config.VERTADIER_FEEDBACK_SECONDS, self._advance_vertadier
        )

    def _advance_vertadier(self):
        with self._lock:
            if self.vertadier is None:
                return
            self.vertadier["index"] += 1
            self.vertadier["feedback"] = None
            finished = self.vertadier["index"] >= len(self.vertadier["words"])
            if finished:
                self.state = STATE_VERTADIER_FIN

        if finished:
            with self._lock:
                v = self.vertadier
            self._prepare_record("vertadier", v["score"], v.get("total_ms", 0), f"{v['score']}/{len(v['words'])}")
            self._broadcast_state()
            # Retour a l'accueil (menu), pas a la veille -- meme choix que
            # Tròba l'objècte (voir docstring en tete de fichier).
            self._start_fin_timer("_vertadier_fin_timer", config.VERTADIER_FIN_DISPLAY_SECONDS)
        else:
            self._broadcast_state()
            self._start_vertadier_word_timer()

    # --- Duèl Occitan (v0.7, jeu a 2 joueurs) --------------------------------
    #
    # Meme structure que Ven de l'occitan (une question a la fois, retour
    # + explication, puis question suivante -- jamais reposee deux fois dans
    # la meme manche), mais avec DEUX reponses independantes a suivre par
    # question (answered_p1/answered_p2) et DEUX scores. Le retour visuel
    # ("feedback") se declenche des que les DEUX joueurs ont repondu, ou au
    # bout du delai si l'un des deux (ou les deux) n'a pas repondu a temps --
    # un joueur qui n'a pas repondu est alors simplement compte faux, sans
    # bloquer indefiniment la partie pour l'autre joueur.

    def start_duel(self):
        self._cancel_all_timers()
        # v1.41 : le Duèl utilise les questions du Quiz Calandreta (une seule
        # liste a saisir) -- voir duel_question_from_quiz().
        with self.app.app_context():
            eligible = [dict(q) for q in quiz_manager.list_questions(only_active=True)]

        if not eligible:
            # Pas encore de questions saisies depuis l'admin : meme principe
            # que Tròba l'objècte sans objet tague / Vertadièr sans mot.
            self.go_to_menu(notice="Pas encara de questions (Quiz Calandreta) per lo Duèl Occitan.")
            return

        random.shuffle(eligible)
        questions = [duel_question_from_quiz(q) for q in eligible[: self._game_setting("duel_occitan", "count", config.DUEL_ROUND_QUESTION_COUNT)]]

        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_DUEL
            self.duel = {
                "questions": questions,
                "index": 0,
                "score_p1": 0,
                "score_p2": 0,
                "answered_p1": None,
                "answered_p2": None,
                "feedback": None,
            }
        self._broadcast_state()
        self._start_duel_question_timer()

    def _start_duel_question_timer(self):
        self._cancel_duel_question_timer()
        with self._lock:
            _arm_deadline_locked(self.duel, self._game_setting("duel_occitan", "seconds", config.DUEL_SECONDS_PER_QUESTION))
        self._start_epoch_timer("_duel_question_timer", self._game_setting("duel_occitan", "seconds", config.DUEL_SECONDS_PER_QUESTION), self._on_duel_timeout)

    def _on_duel_timeout(self):
        with self._lock:
            if self.state != STATE_DUEL or self.duel is None or self.duel["feedback"] is not None:
                return
            self._reveal_duel_locked()
        self._broadcast_state()
        self._schedule_duel_feedback_end()

    def _handle_duel_answer(self, player, choice):
        """`player` vaut "p1" ou "p2". Un joueur qui a deja repondu ne peut
        pas changer d'avis (appuis suivants ignores) -- meme garde-fou que
        Tròba/Vertadièr contre un double declenchement."""
        revealed = False
        with self._lock:
            if self.state != STATE_DUEL or self.duel is None or self.duel["feedback"] is not None:
                return
            key = f"answered_{player}"
            if self.duel[key] is not None:
                return
            self.duel[key] = choice
            if self.duel.get("q_started") is not None:
                self.duel[f"total_ms_{player}"] = self.duel.get(f"total_ms_{player}", 0) + int(
                    (time.monotonic() - self.duel["q_started"]) * 1000)
            if self.duel["answered_p1"] is not None and self.duel["answered_p2"] is not None:
                self._reveal_duel_locked()
                revealed = True
        if revealed:
            self._cancel_duel_question_timer()
        self._broadcast_state()
        if revealed:
            self._schedule_duel_feedback_end()

    def _reveal_duel_locked(self):
        """A appeler avec self._lock deja tenu. Calcule les points (un
        joueur qui n'a pas repondu, ex. en cas de temps ecoule, ne marque
        simplement pas de point) et bascule sur le retour visuel."""
        target = self.duel["questions"][self.duel["index"]]
        correct = target["correct_choice"]
        if self.duel["answered_p1"] == correct:
            self.duel["score_p1"] += 1
        if self.duel["answered_p2"] == correct:
            self.duel["score_p2"] += 1
        # v1.8 : un joueur qui n'a pas repondu compte le temps entier
        if self.duel.get("q_started") is not None:
            full = int((time.monotonic() - self.duel["q_started"]) * 1000)
            for player in ("p1", "p2"):
                if self.duel[f"answered_{player}"] is None:
                    self.duel[f"total_ms_{player}"] = self.duel.get(f"total_ms_{player}", 0) + full
            self.duel["q_started"] = None
        self.duel["feedback"] = "revealed"

    def _schedule_duel_feedback_end(self):
        self._cancel_duel_feedback_timer()
        self._start_epoch_timer("_duel_feedback_timer", config.DUEL_FEEDBACK_SECONDS, self._advance_duel)

    def _advance_duel(self):
        with self._lock:
            if self.duel is None:
                return
            self.duel["index"] += 1
            self.duel["feedback"] = None
            self.duel["answered_p1"] = None
            self.duel["answered_p2"] = None
            finished = self.duel["index"] >= len(self.duel["questions"])
            if finished:
                self.state = STATE_DUEL_FIN

        if finished:
            with self._lock:
                d = self.duel
            # v1.8 : seul le ganhaire entre aux recòrds (pas d'egalite)
            if d["score_p1"] != d["score_p2"]:
                winner = "p1" if d["score_p1"] > d["score_p2"] else "p2"
                self._prepare_record("duel_occitan", d[f"score_{winner}"], d.get(f"total_ms_{winner}", 0),
                                     f"{d[f'score_{winner}']}/{len(d['questions'])}", player=winner)
            self._broadcast_state()
            # Retour a l'accueil (menu), pas a la veille -- meme choix que
            # Tròba l'objècte et Vertadièr (voir docstring en tete de fichier).
            self._start_fin_timer("_duel_fin_timer", config.DUEL_FIN_DISPLAY_SECONDS)
        else:
            self._broadcast_state()
            self._start_duel_question_timer()

    # --- Memòria (v0.72, jeu "associer deux cartes qui vont ensemble") -------
    #
    # 100% a l'ecran/manette (voir docstring en tete de fichier). Navigation :
    # "left"/"right" deplacent le curseur dans une liste a plat de cartes
    # (ordre de lecture -- gauche->droite, haut->bas, en wrap-around, meme
    # principe que la navigation du menu), "select" retourne la carte sous le
    # curseur. Deux cartes retournees qui ne correspondent pas se referment
    # apres un court delai (MEMORIA_REVEAL_SECONDS) ; deux cartes qui
    # correspondent restent revelees definitivement ("matched"). Le contenu
    # d'une carte face cachee n'est JAMAIS envoye au client (voir
    # _memoria_payload) -- meme discipline anti-fuite que Vertadièr/Duèl, pour
    # qu'il ne soit pas possible de "tricher" en lisant le payload reseau.
    #
    # v0.8 : generalisee a 2 variantes de CONTENU (voir MEMORIA_VARIANTS en
    # tete de fichier) qui partagent cette meme mecanique -- start_memoria
    # prend desormais un `activity_id` ("memoria" ou "memoria_vilatge"), et
    # chaque carte porte un "pair_id" (au lieu de "object_id") + un "kind"
    # ("fr" ou "oc") + son "text" -- les 2 cartes d'une paire partagent le
    # meme pair_id, l'une en francais, l'autre en occitan (plus une image).

    @staticmethod
    def _list_memoria_eligible(activity_id, label_id=None):
        """Contenu eligible pour la variante donnee -- objets actifs pour
        "memoria", vilatges actifs pour "memoria_vilatge". A appeler depuis un
        `with self.app.app_context():` (utilise object_manager/village_manager,
        qui font tous deux appel a la base). Partage entre _open_memoria_choice
        et start_memoria pour ne jamais avoir deux implementations de ce
        calcul qui pourraient diverger (v0.9)."""
        if activity_id == "memoria":
            objects = [dict(o) for o in object_manager.list_objects(only_active=True)]
            if label_id:
                # v1.8 : theme = une etiquette, objets actifs avec image
                allowed = label_manager.object_ids_with_labels([label_id]) or set()
                objects = [o for o in objects if o["id"] in allowed and o.get("image_filename")]
            return objects
        return [dict(v) for v in village_manager.list_villages(only_active=True)]

    def _memoria_themes(self, apply_event=True):
        """v1.8 : themes proposes par la tuile Memòria (dans l'app context).
        v1.92 : un evenement peut n'en garder que certains."""
        themes = [
            {"activity_id": "memoria", "label_id": None, "label": "Totes los objèctes", "icon": "memoria",
             "count": len(self._list_memoria_eligible("memoria"))},
            {"activity_id": "memoria_vilatge", "label_id": None, "label": "Vilas e vilatges", "icon": "memoria_vilatge",
             "count": len(self._list_memoria_eligible("memoria_vilatge"))},
        ]
        for label in label_manager.list_labels():
            if label["n_images"] >= MEMORIA_MIN_THEME_IMAGES:
                themes.append({"activity_id": "memoria", "label_id": label["id"], "label": label["name_oc"],
                               "icon": "memoria", "count": len(self._list_memoria_eligible("memoria", label["id"])),
                               "color": label["color"]})
        themes = [t for t in themes if t["count"] >= config.MEMORIA_PAIR_COUNT_SMALL]
        wanted = self._game_setting("memoria", "themes", None) if apply_event else None
        if wanted:
            def key(theme):
                if theme["activity_id"] == "memoria_vilatge":
                    return "vilatges"
                return f"label:{theme['label_id']}" if theme["label_id"] else "all"
            themes = [t for t in themes if key(t) in wanted]
        return themes

    def _open_memoria_choice(self, activity_id):
        """v0.9 : premiere etape du lancement de Memòria/Memòria vilatge --
        ouvre l'ecran "Quantas cartas ?" plutot que de lancer la partie
        directement (voir STATE_MEMORIA_CHOICE/_confirm_memoria_choice plus
        bas). Le controle "assez de contenu pour jouer AU MINIMUM" reste ici
        (avant meme d'afficher un choix, inutile de proposer un choix si le
        visiteur ne peut de toute facon pas jouer) -- identique au controle
        qui existait avant dans start_memoria (v0.83)."""
        self._cancel_all_timers()
        variant = MEMORIA_VARIANTS[activity_id]
        with self.app.app_context():
            if activity_id == "memoria":
                themes = self._memoria_themes()
            else:
                count = len(self._list_memoria_eligible(activity_id))
                themes = [{"activity_id": activity_id, "label_id": None, "label": variant["label_oc"],
                           "icon": activity_id, "count": count}] if count >= config.MEMORIA_PAIR_COUNT_SMALL else []
            eligible_count = len(self._list_memoria_eligible(activity_id))

        if not themes:
            notice = variant["not_enough_notice"].format(
                count=eligible_count, needed=config.MEMORIA_PAIR_COUNT_SMALL
            )
            self.go_to_menu(notice=notice)
            return

        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_MEMORIA_CHOICE
            self.memoria_choice = {"step": "theme", "themes": themes, "selected_index": 0, "notice": None}
        if len(themes) == 1:
            # un seul theme jouable : directement le choix de la taille
            self._open_memoria_size_choice(themes[0])
            return
        self._broadcast_state()
        self._reset_idle_timer(config.MEMORIA_CHOICE_IDLE_SECONDS)

    def _open_memoria_size_choice(self, theme):
        """v1.8 : 2e etape -- « Quantas cartas ? ». 12 parelhs seulement si le
        theme a assez de contenu."""
        options = [p for p in MEMORIA_CHOICE_OPTIONS if p <= theme["count"]] or [MEMORIA_CHOICE_OPTIONS[0]]
        sizes = self._game_setting("memoria", "sizes", None)  # v1.92 : evenement
        if sizes:
            options = [p for p in options if p in sizes] or options[:1]
        with self._lock:
            self.state = MEMORIA_VARIANTS[theme["activity_id"]]["state_choice"]
            self.memoria_choice = {
                "step": "size",
                "theme": theme,
                "themes": (self.memoria_choice or {}).get("themes", []),
                "activity_id": theme["activity_id"],
                "label_id": theme["label_id"],
                "eligible_count": theme["count"],
                "options": options,
                "selected_index": 0,
                "notice": None,
            }
        self._broadcast_state()
        self._reset_idle_timer(config.MEMORIA_CHOICE_IDLE_SECONDS)

    def _choice_option_count_locked(self):
        if self.state == STATE_QUIZ_PLAYERS:
            return 2
        choice = self.memoria_choice or {}
        return len(choice.get("themes") if choice.get("step") == "theme" else choice.get("options") or [])

    def _move_memoria_choice_selection(self, delta):
        with self._lock:
            if self.state == STATE_QUIZ_PLAYERS and self.quiz_players is not None:
                self.quiz_players["selected_index"] = (self.quiz_players["selected_index"] + delta) % 2
            elif self.memoria_choice is None or self.state not in (
                STATE_MEMORIA_CHOICE,
                STATE_MEMORIA_VILATGE_CHOICE,
            ):
                return
            else:
                count = self._choice_option_count_locked() or 1
                self.memoria_choice["selected_index"] = (self.memoria_choice["selected_index"] + delta) % count
                self.memoria_choice["notice"] = None
        self._broadcast_state()
        self._reset_idle_timer(config.MEMORIA_CHOICE_IDLE_SECONDS)

    def _confirm_memoria_choice(self):
        """Valide l'option en surbrillance sur l'ecran "Quantas cartas ?" et
        lance la partie -- sauf si le contenu disponible ne suffit plus pour
        la taille choisie (ex. Fabien a desactive des objets depuis l'admin,
        dans un autre onglet, pendant que l'ecran de choix etait affiche :
        rare en pratique, mais mieux vaut un message clair sur l'ecran de
        choix lui-meme qu'un plantage ou une partie tronquee sans prevenir)."""
        with self._lock:
            if self.state == STATE_QUIZ_PLAYERS:
                players = 2 if (self.quiz_players or {}).get("selected_index") == 1 else 1
            else:
                players = None
        if players is not None:
            self.start_duel() if players == 2 else self.start_quiz()
            return
        with self._lock:
            if self.memoria_choice is None or self.state not in (
                STATE_MEMORIA_CHOICE,
                STATE_MEMORIA_VILATGE_CHOICE,
            ):
                return
            choice = self.memoria_choice
            if choice.get("step") == "theme":
                theme = choice["themes"][choice["selected_index"] % len(choice["themes"])]
            else:
                theme = None
                activity_id = choice["activity_id"]
                label_id = choice.get("label_id")
                eligible_count = choice["eligible_count"]
                options = choice.get("options") or MEMORIA_CHOICE_OPTIONS
                pair_count = options[choice["selected_index"] % len(options)]
        if theme is not None:
            self._open_memoria_size_choice(theme)
            return

        if pair_count > eligible_count:
            with self._lock:
                if self.memoria_choice is not None:
                    self.memoria_choice["notice"] = (
                        f"Pas pro de contengut per {pair_count} parelhs "
                        f"({eligible_count} trobat(s) — causissètz "
                        f"{config.MEMORIA_PAIR_COUNT_SMALL} parelhs)."
                    )
            self._broadcast_state()
            self._reset_idle_timer(config.MEMORIA_CHOICE_IDLE_SECONDS)
            return

        self.start_memoria(activity_id, pair_count, label_id=label_id,
                           theme_label=(choice.get("theme") or {}).get("label"))

    # v0.83 (16/09/2026, signale par Fabien) : chaque carte porte un "pair_id"
    # (au lieu de "object_id") + un "kind" ("fr" ou "oc") + son "text" -- les
    # 2 cartes d'une paire partagent le meme pair_id, l'une en francais,
    # l'autre en occitan.
    def start_memoria(self, activity_id, pair_count, label_id=None, theme_label=None):
        """Lance effectivement la partie -- appele une fois la taille choisie
        sur l'ecran "Quantas cartas ?" (voir _confirm_memoria_choice ci-dessus).
        `pair_count` doit normalement toujours etre l'une des deux valeurs de
        MEMORIA_CHOICE_OPTIONS, deja validee par l'appelant ; reste tout de
        meme borne par le contenu reellement disponible ci-dessous, par
        precaution (meme raisonnement que _confirm_memoria_choice)."""
        self._cancel_all_timers()
        variant = MEMORIA_VARIANTS[activity_id]
        with self.app.app_context():
            eligible = self._list_memoria_eligible(activity_id, label_id)

        if len(eligible) < config.MEMORIA_PAIR_COUNT_SMALL:
            notice = variant["not_enough_notice"].format(
                count=len(eligible), needed=config.MEMORIA_PAIR_COUNT_SMALL
            )
            self.go_to_menu(notice=notice)
            return

        pair_count = min(pair_count, len(eligible))

        random.shuffle(eligible)
        chosen = eligible[:pair_count]

        cards = []
        for item in chosen:
            cards.append({"kind": "fr", "pair_id": item["id"], "text": item["name_fr"]})
            cards.append({"kind": "oc", "pair_id": item["id"], "text": item["name_oc"]})
        random.shuffle(cards)

        with self._lock:
            self._bump_epoch_locked()
            self.state = variant["state"]
            self.memoria_choice = None
            self.memoria = {
                "activity_id": activity_id,
                "cards": cards,
                "cursor": 0,
                "flipped": [],
                "matched": set(),
                "attempts": 0,
                "feedback": None,
                "total_pairs": len(chosen),
                # v1.8 : chrono (depuis la 1re carte retournee), series, score
                "theme_label": theme_label,
                "started_at": None,
                "elapsed": 0,
                "streak": 0,
                "bonus": 0,
                "last_bonus": 0,
                "result": None,
            }
        self._broadcast_state()
        self._reset_idle_timer(config.MEMORIA_IDLE_SECONDS)

    def _move_memoria_cursor(self, delta):
        with self._lock:
            if self.memoria is None or self.state not in (STATE_MEMORIA, STATE_MEMORIA_VILATGE):
                return
            # Pas de deplacement pendant qu'un couple de cartes est expose en
            # attente de refermeture/validation -- meme garde-fou que les
            # autres jeux pendant leur "feedback" (evite de perturber la
            # lecture du resultat en plein milieu).
            if self.memoria["feedback"] is not None:
                return
            total = len(self.memoria["cards"])
            self.memoria["cursor"] = (self.memoria["cursor"] + delta) % total
        self._broadcast_state()
        self._reset_idle_timer(config.MEMORIA_IDLE_SECONDS)

    def _flip_memoria_card(self):
        reveal_pending = False
        finished = False
        with self._lock:
            if self.memoria is None or self.state not in (STATE_MEMORIA, STATE_MEMORIA_VILATGE):
                return
            memoria = self.memoria
            if memoria["feedback"] is not None:
                # Un couple est deja expose en attente de refermeture/
                # validation : on ignore tout nouvel appui sur "select"
                # jusque-la (meme principe que les autres jeux).
                return
            cursor = memoria["cursor"]
            if cursor in memoria["matched"] or cursor in memoria["flipped"]:
                # Carte deja figee (paire trouvee) ou deja retournee cette
                # manche-ci : rien a faire.
                return

            memoria["flipped"].append(cursor)
            if memoria.get("started_at") is None:
                memoria["started_at"] = time.monotonic()
            memoria["last_bonus"] = 0
            if len(memoria["flipped"]) < 2:
                # Premiere carte de la paire : simplement revelee, on attend
                # la seconde -- pas de minuteur tant qu'il n'y a qu'une carte.
                pass
            else:
                first_idx, second_idx = memoria["flipped"]
                same_pair = (
                    memoria["cards"][first_idx]["pair_id"] == memoria["cards"][second_idx]["pair_id"]
                )
                memoria["attempts"] += 1
                memoria["feedback"] = "match" if same_pair else "mismatch"
                if same_pair:
                    memoria["matched"].add(first_idx)
                    memoria["matched"].add(second_idx)
                    finished = len(memoria["matched"]) == len(memoria["cards"])
                    memoria["streak"] = memoria.get("streak", 0) + 1
                    gained = memoria_streak_bonus(memoria["streak"])
                    memoria["bonus"] = memoria.get("bonus", 0) + gained
                    memoria["last_bonus"] = gained
                else:
                    memoria["streak"] = 0
                if finished:
                    seconds = int(time.monotonic() - (memoria.get("started_at") or time.monotonic()))
                    memoria["elapsed"] = seconds
                    memoria["result"] = memoria_score(
                        memoria["total_pairs"], memoria["attempts"], seconds, memoria["bonus"],
                        memoria["total_pairs"] >= config.MEMORIA_PAIR_COUNT_LARGE)
                reveal_pending = True
        self._broadcast_state()
        self._reset_idle_timer(config.MEMORIA_IDLE_SECONDS)
        if reveal_pending:
            self._start_epoch_timer(
                "_memoria_reveal_timer", config.MEMORIA_REVEAL_SECONDS, lambda: self._resolve_memoria_reveal(finished)
            )

    def _resolve_memoria_reveal(self, finished):
        with self._lock:
            if self.memoria is None:
                return
            self.memoria["flipped"] = []
            self.memoria["feedback"] = None
            if finished:
                self.state = MEMORIA_VARIANTS[self.memoria["activity_id"]]["state_fin"]

        if finished:
            with self._lock:
                m = self.memoria
            result = m.get("result") or {}
            board = "memoria_12" if m["total_pairs"] >= config.MEMORIA_PAIR_COUNT_LARGE else "memoria_6"
            self._prepare_record(board, result.get("score", 0), m.get("elapsed", 0) * 1000,
                                 f"{result.get('score', 0)} punts")
            self._broadcast_state()
            # Retour a l'accueil (menu), pas a la veille -- meme choix que les
            # autres jeux (voir docstring en tete de fichier).
            self._start_fin_timer("_memoria_fin_timer", config.MEMORIA_FIN_DISPLAY_SECONDS)
        else:
            self._broadcast_state()

    # --- Quiz Calandreta (v0.8, quiz solo a 3 reponses) -----------------------
    #
    # Meme structure que Ven de l'occitan (1 joueur, une question a la
    # fois, retour + explication puis question suivante, jamais reposee 2x
    # dans la meme manche) mais avec 3 reponses possibles (a/b/c) au lieu de
    # vrai/faux -- voir managers/quiz_manager.py et managers/settings_manager.py
    # (action "answer_3").

    def start_quiz(self):
        self._cancel_all_timers()
        with self.app.app_context():
            eligible = [dict(q) for q in quiz_manager.list_questions(only_active=True)]

        if not eligible:
            self.go_to_menu(notice="Pas encara de question per lo Quiz Calandreta.")
            return

        random.shuffle(eligible)
        questions = eligible[: self._game_setting("quiz_calandreta", "count", config.QUIZ_ROUND_QUESTION_COUNT)]

        with self._lock:
            self._bump_epoch_locked()
            self.state = STATE_QUIZ
            self.quiz = {"questions": questions, "index": 0, "score": 0, "feedback": None}
        self._broadcast_state()
        self._start_quiz_word_timer()

    def _start_quiz_word_timer(self):
        self._cancel_quiz_word_timer()
        with self._lock:
            _arm_deadline_locked(self.quiz, self._game_setting("quiz_calandreta", "seconds", config.QUIZ_SECONDS_PER_QUESTION))
        self._start_epoch_timer("_quiz_word_timer", self._game_setting("quiz_calandreta", "seconds", config.QUIZ_SECONDS_PER_QUESTION), self._on_quiz_timeout)

    def _on_quiz_timeout(self):
        with self._lock:
            if self.state != STATE_QUIZ or self.quiz is None or self.quiz["feedback"] is not None:
                return
            self.quiz["feedback"] = "timeout"
            _clock_stop_locked(self.quiz)
        self._broadcast_state()
        self._schedule_quiz_feedback_end()

    def _handle_quiz_answer(self, choice):
        with self._lock:
            if self.state != STATE_QUIZ or self.quiz is None or self.quiz["feedback"] is not None:
                return
            target = self.quiz["questions"][self.quiz["index"]]
            correct = choice == target["correct_choice"]
            self.quiz["feedback"] = "correct" if correct else "wrong"
            _clock_stop_locked(self.quiz)
            if correct:
                self.quiz["score"] += 1
        self._cancel_quiz_word_timer()
        self._broadcast_state()
        self._schedule_quiz_feedback_end()

    def _schedule_quiz_feedback_end(self):
        self._cancel_quiz_feedback_timer()
        self._start_epoch_timer("_quiz_feedback_timer", config.QUIZ_FEEDBACK_SECONDS, self._advance_quiz)

    def _advance_quiz(self):
        with self._lock:
            if self.quiz is None:
                return
            self.quiz["index"] += 1
            self.quiz["feedback"] = None
            finished = self.quiz["index"] >= len(self.quiz["questions"])
            if finished:
                self.state = STATE_QUIZ_FIN

        if finished:
            with self._lock:
                q = self.quiz
            self._prepare_record("quiz_calandreta", q["score"], q.get("total_ms", 0),
                                 f"{q['score']}/{len(q['questions'])}")
            self._broadcast_state()
            self._start_fin_timer("_quiz_fin_timer", config.QUIZ_FIN_DISPLAY_SECONDS)
        else:
            self._broadcast_state()
            self._start_quiz_word_timer()

    # --- epoch de manche / minuteurs proteges (v0.72, revue de code) ---------
    #
    # Voir "v0.72 (revue de code)" dans la docstring en tete de fichier pour
    # le detail du bug corrige. En resume : un threading.Timer.cancel() ne
    # garantit rien si le timer a deja commence a s'executer, et un timer peut
    # etre cree juste apres qu'un go_to_menu()/nouvelle manche (sur un autre
    # thread : manette ou tag NFC) a deja fini de tout annuler -- il echappe
    # alors a l'annulation et peut agir plus tard sur un etat qui n'est plus
    # le sien. Chaque minuteur de jeu passe desormais par _start_epoch_timer,
    # qui fige l'epoch courante a la creation et l'exige inchangee au moment
    # de l'execution -- sinon le callback est un no-op silencieux.

    def _bump_epoch_locked(self):
        """A appeler avec self._lock deja tenu, au tout debut de chaque point
        d'entree dans un etat de haut niveau (go_to_veille/go_to_menu/
        start_troba/start_vertadier/start_duel/start_memoria) : invalide tout
        minuteur cree pour un etat/une manche precedente.

        v0.10 : pose aussi le verrou d'entree anti double-declenchement (voir
        config.ACTION_LOCKOUT_SECONDS et on_action) -- chaque entree dans un
        etat de haut niveau passe par ici, c'est donc le point unique le plus
        fiable pour armer ce verrou a chaque transition d'ecran, sans avoir a
        le repeter dans chaque go_to_*/start_*."""
        self._epoch += 1
        self._input_lockout_until = time.monotonic() + config.ACTION_LOCKOUT_SECONDS

    def _start_epoch_timer(self, attr_name, seconds, callback):
        """Cree, enregistre (sur self.<attr_name>, pour que les _cancel_*
        existants continuent de fonctionner sans changement) et demarre un
        threading.Timer dont le callback ne s'executera que si aucune
        nouvelle manche n'a ete demarree entre-temps (voir _bump_epoch_locked
        ci-dessus)."""
        with self._lock:
            epoch = self._epoch

        def guarded():
            # v1.03 : sous self._dispatch_lock, comme les actions et les tags
            # (voir __init__) -- le test d'epoch et le callback ne peuvent
            # plus etre separes par une transition d'ecran survenue entre
            # les deux.
            with self._dispatch_lock:
                with self._lock:
                    if epoch != self._epoch:
                        return
                callback()

        timer = threading.Timer(seconds, guarded)
        timer.daemon = True
        setattr(self, attr_name, timer)
        timer.start()

    def _start_fin_timer(self, attr_name, seconds):
        """v1.98 : ecran de fin -- les appuis de la premiere seconde sont
        ignores (l'enfant appuie encore au moment ou la partie se termine et
        ne verrait pas son score), puis suite automatique (_after_fin)."""
        with self._lock:
            self._input_lockout_until = time.monotonic() + (
                config.FIN_LOCKOUT_SECONDS if config.ACTION_LOCKOUT_SECONDS else 0)
        self._start_epoch_timer(attr_name, seconds, self._after_fin)

    # --- minuteur d'inactivite -----------------------------------------------

    def _reset_idle_timer(self, seconds=None):
        """Retour a l'accueil (menu) si personne ne fait rien : depuis
        DESCOBERTA (voir on_tag_scanned, config.IDLE_TIMEOUT_SECONDS) et,
        depuis la v1.22, depuis la Memòria et son ecran "Quantas cartas ?"
        (relance a chaque action du joueur ; seuls jeux sans minuteur de
        question, ils restaient affiches indefiniment une fois abandonnes).
        Le MENU lui-meme n'a pas de minuteur d'inactivite (voir go_to_menu)
        et les autres jeux gerent leur propre rythme (minuteurs de question,
        de retour visuel et de fin de manche)."""
        self._cancel_idle_timer()
        self._start_epoch_timer(
            "_idle_timer", seconds or self.ui.get("return_seconds") or config.IDLE_TIMEOUT_SECONDS, self.go_to_menu
        )

    def _cancel_idle_timer(self):
        if self._idle_timer is not None:
            self._idle_timer.cancel()
            self._idle_timer = None

    def _cancel_troba_word_timer(self):
        if self._troba_word_timer is not None:
            self._troba_word_timer.cancel()
            self._troba_word_timer = None
        if getattr(self, "_troba_hint_timer", None) is not None:
            self._troba_hint_timer.cancel()
            self._troba_hint_timer = None

    def _cancel_troba_feedback_timer(self):
        if self._troba_feedback_timer is not None:
            self._troba_feedback_timer.cancel()
            self._troba_feedback_timer = None

    def _cancel_troba_fin_timer(self):
        if self._troba_fin_timer is not None:
            self._troba_fin_timer.cancel()
            self._troba_fin_timer = None

    def _cancel_vertadier_word_timer(self):
        if self._vertadier_word_timer is not None:
            self._vertadier_word_timer.cancel()
            self._vertadier_word_timer = None

    def _cancel_vertadier_feedback_timer(self):
        if self._vertadier_feedback_timer is not None:
            self._vertadier_feedback_timer.cancel()
            self._vertadier_feedback_timer = None

    def _cancel_vertadier_fin_timer(self):
        if self._vertadier_fin_timer is not None:
            self._vertadier_fin_timer.cancel()
            self._vertadier_fin_timer = None

    def _cancel_duel_question_timer(self):
        if self._duel_question_timer is not None:
            self._duel_question_timer.cancel()
            self._duel_question_timer = None

    def _cancel_duel_feedback_timer(self):
        if self._duel_feedback_timer is not None:
            self._duel_feedback_timer.cancel()
            self._duel_feedback_timer = None

    def _cancel_duel_fin_timer(self):
        if self._duel_fin_timer is not None:
            self._duel_fin_timer.cancel()
            self._duel_fin_timer = None

    def _cancel_memoria_reveal_timer(self):
        if self._memoria_reveal_timer is not None:
            self._memoria_reveal_timer.cancel()
            self._memoria_reveal_timer = None

    def _cancel_memoria_fin_timer(self):
        if self._memoria_fin_timer is not None:
            self._memoria_fin_timer.cancel()
            self._memoria_fin_timer = None

    def _cancel_quiz_word_timer(self):
        if self._quiz_word_timer is not None:
            self._quiz_word_timer.cancel()
            self._quiz_word_timer = None

    def _cancel_quiz_feedback_timer(self):
        if self._quiz_feedback_timer is not None:
            self._quiz_feedback_timer.cancel()
            self._quiz_feedback_timer = None

    def _cancel_quiz_fin_timer(self):
        if self._quiz_fin_timer is not None:
            self._quiz_fin_timer.cancel()
            self._quiz_fin_timer = None

    def _cancel_all_timers(self):
        self._cancel_idle_timer()
        self._cancel_troba_word_timer()
        self._cancel_troba_feedback_timer()
        self._cancel_troba_fin_timer()
        self._cancel_vertadier_word_timer()
        self._cancel_vertadier_feedback_timer()
        self._cancel_vertadier_fin_timer()
        self._cancel_duel_question_timer()
        self._cancel_duel_feedback_timer()
        self._cancel_duel_fin_timer()
        self._cancel_memoria_reveal_timer()
        self._cancel_memoria_fin_timer()
        self._cancel_quiz_word_timer()
        self._cancel_quiz_feedback_timer()
        self._cancel_quiz_fin_timer()
        for name in ("_arcade_warn_timer", "_arcade_stop_timer", "_golut_end_timer", "_golut_fin_timer",
                     "_qa_word_timer", "_qa_timeout_timer", "_qa_feedback_timer", "_qa_fin_timer",
                     "_carta_hint_timer", "_carta_timeout_timer", "_carta_feedback_timer", "_carta_fin_timer"):
            timer = getattr(self, name, None)
            if timer is not None:
                timer.cancel()
                setattr(self, name, None)

    # --- diffusion aux clients (l'ecran du kiosque) ---------------------------

    def _broadcast_state(self):
        payload = self.get_state_payload()
        self.socketio.emit("state_changed", payload, namespace="/kiosk")
        # v1.4 : statistiques d'utilisation -- chaque changement d'ecran est
        # observe (managers/stats_manager.py), sans rien changer aux jeux.
        stats = getattr(self, "stats", None)
        if stats is not None:
            stats.observe(self._stats_snapshot())
        self._arm_veille_timer()

    # --- v1.5 : ecran de veille automatique -------------------------------------------
    # Depuis le MENU seulement (jamais pendant une partie ; les ecrans de fin
    # et les autres ecrans reviennent d'eux-memes au menu). Le minuteur est
    # rearme a chaque changement d'ecran (navigation comprise).

    def _arm_veille_timer(self):
        with self._lock:
            self._veille_token += 1
            token = self._veille_token
            if self._veille_timer is not None:
                self._veille_timer.cancel()
                self._veille_timer = None
            settings = self.diaporama_settings or {}
            if self.state != STATE_MENU or not settings.get("veille_auto"):
                return
            delay = settings.get("veille_seconds") or 600
            timer = threading.Timer(delay, self._on_veille_timer, args=(token, delay))
            timer.daemon = True
            self._veille_timer = timer
        timer.start()

    def _on_veille_timer(self, token, delay):
        from managers import settings_manager
        with self._dispatch_lock:
            with self._lock:
                if token != self._veille_token or self.state != STATE_MENU:
                    return
                settings = dict(self.diaporama_settings or {})
            if not settings_manager.veille_allowed_now(settings):
                # Hors de la plage horaire choisie : on reverifie dans 1 min.
                with self._lock:
                    if token != self._veille_token:
                        return
                    timer = threading.Timer(60, self._on_veille_timer, args=(token, delay))
                    timer.daemon = True
                    self._veille_timer = timer
                timer.start()
                return
            self.go_to_veille(idle_seconds=delay)

    def _stats_snapshot(self):
        with self._lock:
            memoria = None
            if self.memoria:
                memoria = {key: self.memoria.get(key) for key in ("activity_id", "attempts", "total_pairs")}
            return {
                "state": self.state,
                "epoch": self._epoch,
                "idle_seconds": self._veille_reason_idle if self.state == STATE_VEILLE else None,
                "current_object": dict(self.current_object) if self.current_object else None,
                "external": dict(self.external) if self.external else None,
                "troba": dict(self.troba) if self.troba else None,
                "vertadier": dict(self.vertadier) if self.vertadier else None,
                "duel": dict(self.duel) if self.duel else None,
                "quiz": dict(self.quiz) if self.quiz else None,
                "memoria": memoria,
                "golut": {"score": (self.golut.get("result") or {}).get("score")} if self.golut else None,
                "qa": {k: self.qa.get(k) for k in ("index", "score", "feedback")}
                | {"words": [{"id": w["id"], "name_oc": w["name_oc"]} for w in self.qa["words"]],
                   "max_score": len(self.qa["words"]) * (2 if self.qa["rules"]["double"] else 1)} if self.qa else None,
                "carta": {k: self.carta.get(k) for k in ("index", "score", "feedback")}
                | {"words": [{"id": r["id"], "name_oc": r["text_oc"]} for r in self.carta["rounds"]],
                   "max_score": len(self.carta["rounds"]) * (2 if self.carta["rules"]["double"] else 1)}
                if self.carta else None,
                "escota": {"id": self.escota["playing"]["id"], "title": self.escota["playing"]["title"]}
                if self.escota and self.escota.get("playing") else None,
                "anar_visit": self.anar.get("visit") if self.anar else None,
            }

    def get_state_payload(self):
        payload = self._build_state_payload()
        payload["event"] = self._event_payload()
        # v1.8 : ecran de fin -- annonce un recòrd (initiales a l'ecran suivant)
        if str(payload.get("state", "")).endswith("_fin"):
            with self._lock:
                pending = self.pending_record
            payload["record"] = ({"day_rank": pending["day_rank"], "all_rank": pending["all_rank"]}
                                 if pending else None)
            # temps total passe a repondre (departage les recòrds)
            game = {"troba_fin": self.troba, "vertadier_fin": self.vertadier, "quiz_fin": self.quiz,
                    "que_ausisses_fin": self.qa, "carta_fin": self.carta}.get(payload["state"])
            if game is not None:
                payload["time_text"] = "Temps total : " + records_manager.format_ms(game.get("total_ms", 0))
            elif payload["state"] == "duel_fin" and self.duel is not None:
                payload["time_text"] = "Temps total : J1 {} · J2 {}".format(
                    records_manager.format_ms(self.duel.get("total_ms_p1", 0)),
                    records_manager.format_ms(self.duel.get("total_ms_p2", 0)))
        return payload

    def _build_state_payload(self):
        """Reconstruit le payload complet a partir de l'etat courant --
        utilisee aussi bien pour la diffusion en direct que pour l'etat
        envoye a une (re)connexion (voir kiosk_connect() dans app.py), pour
        que les deux ne puissent jamais diverger."""
        with self._lock:
            state = self.state
            current_object = self.current_object
            menu_index = self.menu_index
            menu_notice = self.menu_notice
            menu_activities = list(self.menu_activities)
            menu_extras = list(self.menu_extras)
            menu_ui = {key: self.ui.get(key) for key in ("columns", "show_pose_banner", "show_numbers")}
            troba = dict(self.troba) if self.troba else None
            vertadier = dict(self.vertadier) if self.vertadier else None
            duel = dict(self.duel) if self.duel else None
            memoria = None
            if self.memoria:
                # v0.72 : contrairement a troba/vertadier/duel (dont les seuls
                # champs mutables sont des int/str/None, correctement figes
                # par dict(...)), self.memoria contient une liste ("flipped")
                # et un set ("matched") mutes EN PLACE par _flip_memoria_card/
                # _resolve_memoria_reveal -- un simple dict(self.memoria)
                # laisserait cette copie pointer vers les MEMES objets, lus
                # ici hors verrou pendant qu'un autre thread pourrait encore
                # les modifier. Copie explicite de ces deux champs.
                memoria = dict(self.memoria)
                memoria["flipped"] = list(self.memoria["flipped"])
                memoria["matched"] = set(self.memoria["matched"])
            memoria_choice = dict(self.memoria_choice) if self.memoria_choice else None
            quiz = dict(self.quiz) if self.quiz else None
            external = dict(self.external) if self.external else None

        if state == STATE_VEILLE:
            with self.app.app_context():
                media = [self._media_to_dict(m) for m in media_manager.list_media(only_active=True)]
            event = self.event
            if event and event.get("photos") == "posters":
                media = [m for m in media if m.get("fullscreen")] or media
            elif event and event.get("photos") == "logo" and event.get("logo_filename"):
                media = [{"id": 0, "url": f"/media/branding/{event['logo_filename']}", "media_type": "image",
                          "type": "image", "caption": None, "display_seconds": None, "fullscreen": True}]
            settings = self.diaporama_settings or {}
            return {"state": state, "media": media, "diaporama": {key: settings.get(key) for key in (
                "banner", "banner_oc", "banner_fr", "banner_position", "transitions", "order", "seconds")},
                "records": self._diaporama_records(), "partners": self._diaporama_partners()}

        if state == STATE_DESCOBERTA:
            return {"state": state, "object": current_object}

        if state == STATE_MENU:
            return {
                "state": state,
                "activities": menu_activities,
                "extras": menu_extras,
                "selected_index": menu_index,
                "notice": menu_notice,
                # v1.5 : options d'affichage (Configuracion > Jòcs e interfàcia)
                "ui": menu_ui,
            }

        if state in (STATE_TROBA, STATE_TROBA_FIN):
            return self._troba_payload(state, troba)

        if state in (STATE_VERTADIER, STATE_VERTADIER_FIN):
            return self._vertadier_payload(state, vertadier)

        if state in (STATE_DUEL, STATE_DUEL_FIN):
            return self._duel_payload(state, duel)

        if state in (STATE_MEMORIA_CHOICE, STATE_MEMORIA_VILATGE_CHOICE):
            return self._memoria_choice_payload(state, memoria_choice)

        if state == STATE_INITIALS:
            return self._initials_payload()

        if state == STATE_RECORDS:
            return self._records_payload()

        if state in (STATE_ESCOTA, STATE_ESCOTA_PLAY):
            return self._escota_payload(state)

        if state in (STATE_ANAR, STATE_ANAR_DETAIL):
            return self._anar_payload(state)

        if state in (STATE_GOLUT, STATE_GOLUT_FIN):
            return self._golut_payload(state)

        if state in (STATE_QA, STATE_QA_FIN):
            return self._qa_payload(state)

        if state in (STATE_CARTA, STATE_CARTA_FIN):
            return self._carta_payload(state)

        if state == STATE_QUIZ_PLAYERS:
            with self._lock:
                selected = (self.quiz_players or {}).get("selected_index", 0)
            return {
                "state": state, "eyebrow": "Quiz", "title": "Quants jogadors ?", "selected_index": selected,
                "notice": None,
                "options": [
                    {"label": "1 jogador", "sub": "3 responsas", "icon": "quiz_calandreta", "available": True},
                    {"label": "2 jogadors", "sub": "Duèl : lo mai rapid ganha", "icon": "duel_occitan", "available": True},
                ],
            }

        if state in (STATE_MEMORIA, STATE_MEMORIA_FIN, STATE_MEMORIA_VILATGE, STATE_MEMORIA_VILATGE_FIN):
            return self._memoria_payload(state, memoria)

        if state in (STATE_QUIZ, STATE_QUIZ_FIN):
            return self._quiz_payload(state, quiz)

        if state == STATE_EXTERNE:
            return {"state": state, **(external or {})}

        return {"state": state}

    @staticmethod
    def _media_to_dict(row):
        return {
            "filename": row["filename"],
            "media_type": row["media_type"],
            "caption": row["caption"],
            # v1.5 : vide = duree par defaut choisie dans Configuracion > Diaporama.
            "display_seconds": row["display_seconds"],
            "fullscreen": bool(row["fullscreen"]) if "fullscreen" in row.keys() else False,
        }

    def _troba_payload(self, state, troba):
        if troba is None:
            # Etat incoherent (ne devrait pas arriver) -- on repli sur le menu
            # plutot que de renvoyer un payload que le client ne saurait pas
            # afficher.
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}

        total = len(troba["words"])
        if state == STATE_TROBA_FIN:
            return {"state": state, "score": troba["score"], "total": total}

        current_word = troba["words"][troba["index"]]
        return {
            "state": state,
            "index": troba["index"],
            "total": total,
            "score": troba["score"],
            "feedback": troba["feedback"],
            "word_oc": current_word["name_oc"],
            "word_fr": current_word["name_fr"],
            # v0.6 : l'image n'est envoyee que pour le retour visuel
            # (correct/faux/temps ecoule), jamais pendant la recherche --
            # sinon ca donnerait la reponse avant que l'enfant ait pose
            # l'objet. Signale par Fabien : "dans le jeu [...] l'image ne
            # remonte pas" (aucune image n'apparaissait, meme en retour).
            "image_filename": current_word["image_filename"] if troba["feedback"] else None,
            # v0.83 (demande par Fabien) : meme discipline anti-fuite que
            # l'image ci-dessus -- avant ce correctif, "audio_filename"
            # etait envoye en PERMANENCE (des la recherche), ce qui aurait
            # permis de deviner/reveler le mot a trouver avant meme de poser
            # l'objet si jamais le client s'en etait servi (il ne le
            # faisait pas encore, mais c'etait une fuite de donnees dormante
            # dans le payload). Desormais uniquement transmis une fois la
            # reponse donnee, pour que kiosk.js puisse jouer le son de
            # l'objet trouve en retour (voir showTroba dans kiosk.js).
            "audio_filename": current_word["audio_filename"] if troba["feedback"] else None,
            "seconds_per_word": self._troba_seconds(),  # 0 = sans limite (v1.8)
            "time_left": _time_left(troba),
            "skip_enabled": self._game_setting("troba_objecte", "skip", True),
            "hint": (current_word.get("name_fr") or "")[:1].upper() if troba.get("hint") and not troba["feedback"] else None,
        }

    def _vertadier_payload(self, state, vertadier):
        if vertadier is None:
            # Etat incoherent (ne devrait pas arriver) -- meme repli que
            # _troba_payload ci-dessus.
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}

        total = len(vertadier["words"])
        if state == STATE_VERTADIER_FIN:
            return {"state": state, "score": vertadier["score"], "total": total}

        current_word = vertadier["words"][vertadier["index"]]
        payload = {
            "state": state,
            "index": vertadier["index"],
            "total": total,
            "score": vertadier["score"],
            "feedback": vertadier["feedback"],
            "word_fr": current_word["word_fr"],
            "seconds_per_word": self._game_setting("vertadier", "seconds", config.VERTADIER_SECONDS_PER_WORD),
            "time_left": _time_left(vertadier),
        }
        if vertadier["feedback"] is not None:
            # Revele la reponse + l'explication seulement une fois qu'une
            # reponse a ete donnee (ou le temps ecoule) -- jamais avant, pour
            # ne pas spoiler le mot affiche.
            payload["is_occitan"] = bool(current_word["is_occitan"])
            payload["explanation"] = current_word["explanation"]
        return payload

    def _duel_payload(self, state, duel):
        if duel is None:
            # Etat incoherent (ne devrait pas arriver) -- meme repli que
            # _troba_payload/_vertadier_payload ci-dessus.
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}

        total = len(duel["questions"])
        if state == STATE_DUEL_FIN:
            score_p1 = duel["score_p1"]
            score_p2 = duel["score_p2"]
            if score_p1 > score_p2:
                winner = "p1"
            elif score_p2 > score_p1:
                winner = "p2"
            else:
                winner = "tie"
            return {
                "state": state,
                "score_p1": score_p1,
                "score_p2": score_p2,
                "total": total,
                "winner": winner,
            }

        current_question = duel["questions"][duel["index"]]
        payload = {
            "state": state,
            "index": duel["index"],
            "total": total,
            "score_p1": duel["score_p1"],
            "score_p2": duel["score_p2"],
            "answered_p1": duel["answered_p1"],
            "answered_p2": duel["answered_p2"],
            "feedback": duel["feedback"],
            "question_fr": current_question["question_fr"],
            "choice_a": current_question["choice_a"],
            "choice_b": current_question["choice_b"],
            "seconds_per_question": self._game_setting("duel_occitan", "seconds", config.DUEL_SECONDS_PER_QUESTION),
            "time_left": _time_left(duel),
        }
        if duel["feedback"] is not None:
            # Revele la bonne reponse + l'explication seulement une fois que
            # les deux joueurs ont repondu (ou le temps ecoule) -- jamais
            # avant, pour ne pas influencer le joueur le plus lent.
            payload["correct_choice"] = current_question["correct_choice"]
            payload["explanation"] = current_question["explanation"]
        return payload

    @staticmethod
    def _memoria_choice_payload(state, choice):
        """v0.9 : ecran "Quantas cartas ?" -- propose les 2 tailles definies
        par MEMORIA_CHOICE_OPTIONS, chacune marquee "available" ou non selon
        le contenu reellement eligible au moment ou l'ecran a ete ouvert
        (voir _open_memoria_choice). Le client peut ainsi griser/annoter
        l'option non jouable sans avoir a redemander au serveur."""
        if choice is None:
            # Etat incoherent (ne devrait pas arriver) -- meme repli que les
            # autres jeux ci-dessous.
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}

        if choice.get("step") == "theme":
            return {
                "state": state, "eyebrow": "Memòria", "title": "Quin tèma ?", "activity_label_oc": "Memòria",
                "options": [{"label": t["label"], "sub": f"{t['count']} parelhs possibles", "icon": t["icon"],
                             "available": True, "color": t.get("color")} for t in choice["themes"]],
                "selected_index": choice["selected_index"], "notice": choice["notice"],
            }
        theme_label = (choice.get("theme") or {}).get("label")
        activity_label_oc = theme_label or MEMORIA_VARIANTS[choice["activity_id"]]["label_oc"]
        options = [
            {
                "pairs": pairs,
                "cards": pairs * 2,
                "available": pairs <= choice["eligible_count"],
                "label": f"{pairs} parelhs",
                "sub": f"{pairs * 2} cartas" + (" · score × 2" if pairs >= config.MEMORIA_PAIR_COUNT_LARGE else ""),
                "icon": choice["activity_id"],
            }
            for pairs in choice.get("options") or MEMORIA_CHOICE_OPTIONS
        ]
        return {
            "state": state,
            "eyebrow": "Memòria · " + activity_label_oc if theme_label else activity_label_oc,
            "title": "Quantas cartas ?",
            "activity_label_oc": activity_label_oc,
            "options": options,
            "selected_index": choice["selected_index"],
            "notice": choice["notice"],
        }

    @staticmethod
    def _memoria_payload(state, memoria):
        if memoria is None:
            # Etat incoherent (ne devrait pas arriver) -- meme repli que les
            # autres jeux ci-dessus.
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}

        total_pairs = memoria["total_pairs"]
        # v0.8 : le libelle occitan de l'activite en cours ("Memòria" ou
        # "Memòria vilatge") est envoye avec le payload, pour que le client
        # puisse afficher le bon en-tete SANS avoir besoin de 2 ecrans
        # distincts -- les deux variantes partagent le meme gabarit HTML/JS
        # (voir MEMORIA_VARIANTS en tete de fichier).
        activity_label_oc = MEMORIA_VARIANTS[memoria["activity_id"]]["label_oc"]
        if memoria.get("theme_label"):
            activity_label_oc = memoria["theme_label"]
        if state in (STATE_MEMORIA_FIN, STATE_MEMORIA_VILATGE_FIN):
            return {
                "state": state,
                "attempts": memoria["attempts"],
                "total_pairs": total_pairs,
                "activity_label_oc": activity_label_oc,
                "seconds": memoria.get("elapsed", 0),
                "result": memoria.get("result"),
            }

        matched = memoria["matched"]
        flipped = memoria["flipped"]
        cards_payload = []
        for idx, card in enumerate(memoria["cards"]):
            visible = idx in matched or idx in flipped
            entry = {
                "matched": idx in matched,
                "flipped": idx in flipped,
                # Le contenu (kind/text) n'est envoye que si la carte est
                # effectivement visible cote client (retournee ou figee) --
                # jamais pour une carte face cachee, pour qu'il ne soit pas
                # possible de "lire" la grille entiere via le payload reseau
                # (meme discipline anti-fuite que Vertadièr/Duèl).
                # v0.8 : "kind" vaut desormais "fr" ou "oc" (mot francais ou
                # occitan) au lieu de "image"/"word" -- voir start_memoria.
                "kind": card["kind"] if visible else None,
            }
            if visible:
                entry["text"] = card["text"]
            cards_payload.append(entry)

        return {
            "state": state,
            "cards": cards_payload,
            "cursor": memoria["cursor"],
            "matched_pairs": len(matched) // 2,
            "total_pairs": total_pairs,
            "attempts": memoria["attempts"],
            "feedback": memoria["feedback"],
            "activity_label_oc": activity_label_oc,
            # v1.8 : chrono (secondes ecoulees, None avant la 1re carte), serie
            "elapsed": (round(time.monotonic() - memoria["started_at"], 1)
                        if memoria.get("started_at") is not None and memoria.get("result") is None
                        else memoria.get("elapsed") if memoria.get("result") else None),
            "streak": memoria.get("streak", 0),
            "bonus": memoria.get("bonus", 0),
            "last_bonus": memoria.get("last_bonus", 0),
        }

    def _quiz_payload(self, state, quiz):
        if quiz is None:
            # Etat incoherent (ne devrait pas arriver) -- meme repli que les
            # autres jeux ci-dessus.
            return {"state": STATE_MENU, "activities": MENU_ACTIVITIES, "selected_index": 0, "notice": None}

        total = len(quiz["questions"])
        if state == STATE_QUIZ_FIN:
            return {"state": state, "score": quiz["score"], "total": total}

        current_question = quiz["questions"][quiz["index"]]
        payload = {
            "state": state,
            "index": quiz["index"],
            "total": total,
            "score": quiz["score"],
            "feedback": quiz["feedback"],
            "question_fr": current_question["question_fr"],
            "choice_a": current_question["choice_a"],
            "choice_b": current_question["choice_b"],
            "choice_c": current_question["choice_c"],
            "seconds_per_question": self._game_setting("quiz_calandreta", "seconds", config.QUIZ_SECONDS_PER_QUESTION),
            "time_left": _time_left(quiz),
        }
        if quiz["feedback"] is not None:
            # Revele la bonne reponse + l'explication seulement une fois
            # qu'une reponse a ete donnee (ou le temps ecoule) -- jamais
            # avant, meme discipline anti-fuite que Vertadièr/Duèl.
            payload["correct_choice"] = current_question["correct_choice"]
            payload["explanation"] = current_question["explanation"]
        return payload

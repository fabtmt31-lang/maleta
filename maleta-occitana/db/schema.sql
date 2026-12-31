-- Maleta Occitana - schema SQLite
--
-- Etape 1 : uniquement ce dont a besoin le mode "Descobèrta d'objèctes".
-- Etape 2 : ajout de la table `media_items` pour le "Cadre fotó & vidèo"
-- (le jeu "Tròba l'objècte" n'a besoin d'aucune nouvelle table, il reutilise
-- `objects`/`tags`). Vertadièr o Occitan et le Quiz Calandreta restent pour
-- une étape ultérieure, une fois leur contenu vérifié avec une source fiable.
--
-- init_db() (db/database.py) rejoue ce fichier a chaque demarrage via
-- CREATE TABLE IF NOT EXISTS : ajouter une table ici suffit, aucune
-- migration a ecrire a la main pour une base existante.

CREATE TABLE IF NOT EXISTS objects (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name_oc       TEXT NOT NULL,              -- mot occitan (ex: "Fromatge")
    name_fr       TEXT NOT NULL,              -- traduction francaise (ex: "Fromage")
    category      TEXT,                       -- ex: "nourriture", "animaux", "nature", "familha"
    image_filename TEXT,                      -- nom de fichier dans media/objects/images/
    audio_filename TEXT,                      -- nom de fichier dans media/objects/audio/
    active        INTEGER NOT NULL DEFAULT 1, -- desactivable sans supprimer (cf. concept admin)
    sort_order    INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Association objet <-> tag NFC. Un objet peut (temporairement) n'avoir aucun
-- tag associe -- utile pour préparer le contenu avant d'avoir les tags en main.
CREATE TABLE IF NOT EXISTS tags (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    uid         TEXT NOT NULL UNIQUE,   -- UID physique du tag NFC, lu via "Associer un tag"
    object_id   INTEGER,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (object_id) REFERENCES objects(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_tags_object_id ON tags(object_id);

-- Etape 2 : bibliotheque de medias pour le mode "Cadre fotó & vidèo"
-- (diaporama / ecran de veille). Une entree = une photo ou une video.
CREATE TABLE IF NOT EXISTS media_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    filename        TEXT NOT NULL,              -- nom de fichier dans media/library/
    media_type      TEXT NOT NULL,              -- 'image' ou 'video', deduit de l'extension a l'upload
    caption         TEXT,                       -- legende optionnelle affichee sur le diaporama
    display_seconds INTEGER,                    -- duree d'affichage (images uniquement) ; NULL = valeur par defaut (Configuracion > Diaporama)
    fullscreen      INTEGER NOT NULL DEFAULT 0, -- v1.5 : « affiche » -- toujours seule, entiere, sans effet
    active          INTEGER NOT NULL DEFAULT 1, -- desactivable sans supprimer, meme principe que les objets
    sort_order      INTEGER NOT NULL DEFAULT 0, -- ordre d'affichage dans la boucle (modifiable via les fleches monter/descendre de l'admin)
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_media_items_sort_order ON media_items(sort_order);

-- v0.2 : reglages generaux modifiables depuis l'admin (Configuration), au
-- lieu de rester figes dans des variables d'environnement -- PIN admin,
-- theme de couleur, logo/croix personnalises, mapping manette. Simple table
-- cle/valeur (toutes les valeurs en TEXT, y compris les mappings serialises
-- en JSON) : voir managers/settings_manager.py pour les cles connues et
-- leurs valeurs par defaut.
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

-- v0.2 : jeu "Vertadièr o Occitan" -- un mot/une expression francaise est
-- proposee, le visiteur repond s'il pense qu'elle vient de l'occitan ou non.
-- Contenu volontairement VIDE a la livraison (voir concept-borne-interactive.md,
-- "Vertadièr o Occitan" : la liste doit etre construite avec une source
-- fiable, jamais improvisee au moment du developpement) -- a remplir depuis
-- l'admin, meme principe que les objets.
CREATE TABLE IF NOT EXISTS vertadier_words (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    word_fr     TEXT NOT NULL,               -- mot/expression francaise proposee au visiteur
    is_occitan  INTEGER NOT NULL,            -- 1 = vertadièr (vient de l'occitan), 0 = fals
    explanation TEXT,                        -- courte explication affichee apres la reponse
    source      TEXT,                        -- reference utilisee pour verifier (CNRTL, IEO...)
    active      INTEGER NOT NULL DEFAULT 1,
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_vertadier_sort_order ON vertadier_words(sort_order);

-- v0.7 : jeu "Duèl Occitan" -- 2 joueurs, une question de culture/langue
-- occitane avec 2 reponses possibles (choice_a / choice_b), chaque joueur
-- repond de son cote avec ses propres boutons manette. Meme principe de
-- contenu que vertadier_words : VOLONTAIREMENT VIDE a la livraison, a
-- construire avec une source fiable (CNRTL, Institut d'Estudis Occitan...),
-- jamais improvise au moment du developpement (voir
-- concept-borne-interactive.md, "Decisions de contenu et nouvelles
-- activites (15/09/2026)").
CREATE TABLE IF NOT EXISTS duel_questions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    question_fr    TEXT NOT NULL,               -- question posee (francais)
    choice_a       TEXT NOT NULL,                -- libelle de la reponse A
    choice_b       TEXT NOT NULL,                -- libelle de la reponse B
    correct_choice TEXT NOT NULL,                -- 'a' ou 'b'
    explanation    TEXT,                         -- courte explication affichee apres la reponse
    source         TEXT,                         -- reference utilisee pour verifier (CNRTL, IEO...)
    active         INTEGER NOT NULL DEFAULT 1,
    sort_order     INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_duel_questions_sort_order ON duel_questions(sort_order);

-- v0.8 : jeu "Memòria vilatge" -- meme mecanique que "Memòria" (voir
-- managers/game_controller.py, MEMORIA_VARIANTS) mais sur des noms de
-- villes/vilatges plutot que des objets : une carte montre le nom francais,
-- l'autre le nom occitan. Contenu volontairement VIDE a la livraison, meme
-- principe que vertadier_words/duel_questions : a construire avec une source
-- fiable (CNRTL, Institut d'Estudis Occitan...), jamais improvise.
CREATE TABLE IF NOT EXISTS villages (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name_fr     TEXT NOT NULL,               -- nom francais (ex: "Toulouse")
    name_oc     TEXT NOT NULL,               -- nom occitan (ex: "Tolosa")
    source      TEXT,                        -- reference utilisee pour verifier (CNRTL, IEO...)
    active      INTEGER NOT NULL DEFAULT 1,
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_villages_sort_order ON villages(sort_order);

-- v0.8 : jeu "Quiz Calandreta" -- question de culture/langue occitane avec
-- 3 reponses possibles (choice_a / choice_b / choice_c). Meme principe de
-- contenu que vertadier_words/duel_questions : VOLONTAIREMENT VIDE a la
-- livraison, a construire avec une source fiable (CNRTL, Institut d'Estudis
-- Occitan...), jamais improvise au moment du developpement.
CREATE TABLE IF NOT EXISTS quiz_questions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    question_fr    TEXT NOT NULL,               -- question posee (francais)
    choice_a       TEXT NOT NULL,                -- libelle de la reponse A
    choice_b       TEXT NOT NULL,                -- libelle de la reponse B
    choice_c       TEXT NOT NULL,                -- libelle de la reponse C
    correct_choice TEXT NOT NULL,                -- 'a', 'b' ou 'c'
    explanation    TEXT,                         -- courte explication affichee apres la reponse
    source         TEXT,                         -- reference utilisee pour verifier (CNRTL, IEO...)
    active         INTEGER NOT NULL DEFAULT 1,
    sort_order     INTEGER NOT NULL DEFAULT 0,
    created_at     TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_quiz_questions_sort_order ON quiz_questions(sort_order);

-- v1.3 : centre de jòcs (jeux caches, Admin > Jòcs amagats) -- bibliotheque
-- des jeux NES / Mega Drive. Les fichiers (ROM) sont dans media/roms/ et sont
-- AJOUTES PAR L'ECOLE : jamais livres avec la Maleta, jamais exportes.
CREATE TABLE IF NOT EXISTS roms (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    system          TEXT NOT NULL,              -- 'nes', 'snes', 'md' (Mega Drive), 'a26' (Atari 2600)
    filename        TEXT NOT NULL,              -- nom de fichier dans media/roms/
    cover_filename  TEXT,                       -- jaquette facultative, media/roms/covers/
    players         TEXT,                       -- texte libre affiche (ex. "1-2")
    active          INTEGER NOT NULL DEFAULT 1,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- v1.4 : statistiques d'utilisation (Admin > Estadísticas, voir
-- managers/stats_manager.py). Anonymes : aucune donnee sur les joueurs.
-- Heures locales de la borne, format "AAAA-MM-JJ HH:MM:SS".
CREATE TABLE IF NOT EXISTS stats_visits (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at  TEXT NOT NULL,             -- sortie de veille
    ended_at    TEXT,                      -- retour en veille (NULL = en cours)
    last_seen   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_stats_visits_started ON stats_visits(started_at);

CREATE TABLE IF NOT EXISTS stats_sessions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    visit_id    INTEGER,
    activity    TEXT NOT NULL,             -- troba_objecte, vertadier, ... descoberta, aprene, jocs
    detail      TEXT,                      -- objet consulte, jeu retro...
    started_at  TEXT NOT NULL,
    ended_at    TEXT,                      -- NULL = en cours
    last_seen   TEXT NOT NULL,
    outcome     TEXT,                      -- 'finie', 'abandon', NULL (pas de notion de fin)
    score       INTEGER,                   -- bonnes reponses (Memòria : coups joues)
    total       INTEGER                    -- questions posees (Memòria : paires)
);
CREATE INDEX IF NOT EXISTS idx_stats_sessions_started ON stats_sessions(started_at);

CREATE TABLE IF NOT EXISTS stats_answers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id  INTEGER,
    activity    TEXT NOT NULL,
    item_id     INTEGER,
    label       TEXT,
    correct     INTEGER NOT NULL,          -- 1 juste, 0 faux ou temps ecoule
    at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_stats_answers_at ON stats_answers(at);

-- Totaux par jour, gardes apres l'effacement du detail (plus de 2 ans).
CREATE TABLE IF NOT EXISTS stats_daily (
    day         TEXT NOT NULL,             -- AAAA-MM-JJ
    activity    TEXT NOT NULL,             -- '_visites' pour les visites
    sessions    INTEGER NOT NULL DEFAULT 0,
    finished    INTEGER NOT NULL DEFAULT 0,
    seconds     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (day, activity)
);

-- v1.8 : etiquettes des objets (liste officielle, sans doublon) -- remplacent
-- l'ancien champ libre objects.category (garde en base, plus utilise).
CREATE TABLE IF NOT EXISTS labels (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name_oc     TEXT NOT NULL,
    name_fr     TEXT,
    color       TEXT,
    sort_order  INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS object_labels (
    object_id   INTEGER NOT NULL,
    label_id    INTEGER NOT NULL,
    PRIMARY KEY (object_id, label_id),
    FOREIGN KEY (object_id) REFERENCES objects(id) ON DELETE CASCADE,
    FOREIGN KEY (label_id) REFERENCES labels(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_object_labels_label ON object_labels(label_id);

-- v1.8 : recòrds (scores du jour et de toujours). Jamais exportes (comme
-- les statistiques), gardes 2 ans. Classement : score decroissant, puis
-- temps total le plus court (total_ms), puis le plus ancien.
CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game TEXT NOT NULL,
    initials TEXT NOT NULL,
    score INTEGER NOT NULL,
    total_ms INTEGER,
    score_text TEXT,
    day TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX IF NOT EXISTS idx_scores_game_day ON scores (game, day);

-- v1.8 : Escota occitan (sons et videos en occitan, rangés par rubrique)
CREATE TABLE IF NOT EXISTS escota_rubrics (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS escota_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT NOT NULL,
    rubric_id       INTEGER,
    filename        TEXT NOT NULL,
    media_kind      TEXT NOT NULL DEFAULT 'audio',
    thumb_filename  TEXT,
    lyrics          TEXT,
    duration        INTEGER,
    active          INTEGER NOT NULL DEFAULT 1,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (rubric_id) REFERENCES escota_rubrics(id) ON DELETE SET NULL
);

-- « Anar mai luènh » -- ressources pour continuer l'occitan a la maison
-- (sites, medias, jeux...), classees par theme. Sur la borne (hors ligne) : un
-- QR code ; sur le site et la demo : le lien. vistas / clics : compteurs.
CREATE TABLE IF NOT EXISTS ressorsa_temas (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name_oc     TEXT NOT NULL UNIQUE,
    name_fr     TEXT NOT NULL DEFAULT '',
    icon        TEXT NOT NULL DEFAULT 'globe',
    color       TEXT NOT NULL DEFAULT '#3F7FBF',
    sort_order  INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ressorsas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    tema_id         INTEGER,
    title           TEXT NOT NULL,
    desc_oc         TEXT,
    desc_fr         TEXT,
    url             TEXT NOT NULL,
    thumb_filename  TEXT,
    active          INTEGER NOT NULL DEFAULT 1,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    vistas          INTEGER NOT NULL DEFAULT 0,
    clics           INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tema_id) REFERENCES ressorsa_temas(id) ON DELETE SET NULL
);

-- v1.92 : evenements (fete, salon...) -- la borne « s'habille » pendant leurs
-- dates (bandeau, jeux, theme, recòrds propres). Options en JSON.
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    subtitle TEXT,
    starts_at TEXT NOT NULL,
    ends_at TEXT NOT NULL,
    auto INTEGER NOT NULL DEFAULT 1,
    manual TEXT NOT NULL DEFAULT '',
    logo_filename TEXT,
    options TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- v1.94 : « Ont es ? » -- jeu de la carte (Senta Gabèla). Un type de lieu
-- (la bolangeriá) a des phrases et un ou plusieurs points sur la carte.
-- x, y : position du picto ; door_x, door_y : vraie porte (trait), de 0 a 1
-- dans l'image de la carte.
CREATE TABLE IF NOT EXISTS carta_types (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    key             TEXT,
    name_oc         TEXT NOT NULL,
    name_fr         TEXT,
    picto           TEXT,
    picto_filename  TEXT,
    audio_filename  TEXT,
    multi_text      TEXT,
    active          INTEGER NOT NULL DEFAULT 1,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS carta_phrases (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    type_id         INTEGER NOT NULL,
    text_oc         TEXT NOT NULL,
    text_fr         TEXT,
    audio_filename  TEXT,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (type_id) REFERENCES carta_types(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS carta_points (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    type_id              INTEGER NOT NULL,
    label                TEXT,
    address              TEXT,
    x                    REAL NOT NULL DEFAULT 0.5,
    y                    REAL NOT NULL DEFAULT 0.5,
    door_x               REAL,
    door_y               REAL,
    placed               INTEGER NOT NULL DEFAULT 1,
    logo_filename        TEXT,
    photo_filename       TEXT,
    name_audio_filename  TEXT,
    partner              INTEGER NOT NULL DEFAULT 0,
    partner_from         TEXT,
    partner_to           TEXT,
    osm_ref              TEXT,
    active               INTEGER NOT NULL DEFAULT 1,
    sort_order           INTEGER NOT NULL DEFAULT 0,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (type_id) REFERENCES carta_types(id) ON DELETE CASCADE
);

-- v1.99 : Ont es ? -- une PHRASE a un ou plusieurs LIEUX pour bonnes reponses.
-- Le lieu porte lui-meme son picto et son nom (plus de « types de lieux »).
-- carta_types / carta_phrases / carta_points ne servent plus : leur contenu
-- est repris une seule fois (carta_manager.ensure_seeded), puis elles restent
-- telles quelles, pour un retour eventuel a la version d'avant.
CREATE TABLE IF NOT EXISTS carta_places (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    key                  TEXT,               -- modele (« bolangier »), pour l'import OpenStreetMap
    name_oc              TEXT NOT NULL,
    name_fr              TEXT,
    picto                TEXT,
    picto_filename       TEXT,
    audio_filename       TEXT,               -- nom occitan dit
    label                TEXT,               -- nom du commerce
    address              TEXT,
    x                    REAL NOT NULL DEFAULT 0.5,
    y                    REAL NOT NULL DEFAULT 0.5,
    door_x               REAL,
    door_y               REAL,
    placed               INTEGER NOT NULL DEFAULT 1,
    logo_filename        TEXT,
    photo_filename       TEXT,
    name_audio_filename  TEXT,               -- nom du commerce dit
    partner              INTEGER NOT NULL DEFAULT 0,
    partner_from         TEXT,
    partner_to           TEXT,
    osm_ref              TEXT,
    active               INTEGER NOT NULL DEFAULT 1,
    sort_order           INTEGER NOT NULL DEFAULT 0,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS carta_questions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    text_oc         TEXT NOT NULL,
    text_fr         TEXT,
    audio_filename  TEXT,
    multi_text      TEXT,
    active          INTEGER NOT NULL DEFAULT 1,
    sort_order      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS carta_answers (
    question_id  INTEGER NOT NULL,
    place_id     INTEGER NOT NULL,
    PRIMARY KEY (question_id, place_id),
    FOREIGN KEY (question_id) REFERENCES carta_questions(id) ON DELETE CASCADE,
    FOREIGN KEY (place_id) REFERENCES carta_places(id) ON DELETE CASCADE
);


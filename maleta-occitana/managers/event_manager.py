"""v1.92 : Eveniments (Configuracion > Eveniments).

Une fete, un salon, une journee portes ouvertes : prepare a l'avance, il
« habille » la borne pendant ses dates (bandeau, jeux proposes, jeu mis en
avant, theme, recòrds propres, photos de la veille, phrase de fin, reglages
des jeux), puis tout revient tout seul a la normale. Rien n'est modifie dans
les reglages habituels.

Un evenement est :
- « auto » : actif de son debut a sa fin (sauf s'il est termine a la main) ;
- a la main : actif entre « Demarrer » et « Terminer ».
Un seul evenement actif a la fois : deux evenements qui se chevauchent sont
refuses. Les evenements partent dans l'export du contenu, sans leurs scores.
"""

import datetime
import json

from db.database import get_db

FMT = "%Y-%m-%dT%H:%M"
BANNER_COLORS = [("red", "#B3141C"), ("yellow", "#F5C518"), ("green", "#1E6B3A"), ("blue", "#24489A"),
                 ("black", "#1C1210")]
PHOTO_MODES = [("all", "toutes"), ("posters", "affiches seules"), ("logo", "l'affiche de l'événement seule")]
# Jeux que l'on peut proposer (ids de settings_manager.GAME_IDS) + arcade epinglee
EVENT_GAMES = [("troba_objecte", "Tròba l'objècte"), ("vertadier", "Ven de l'occitan ?"),
               ("memoria", "Memòria"), ("quiz_calandreta", "Quiz"), ("calandreta_golut", "Calandreta golut"),
               ("que_ausisses", "Qué ausisses ?"), ("carta", "Ont es ?"), ("escota_occitan", "Escota occitan"),
               ("anar_mai_luenh", "Anar mai luènh"), ("arcade", "Arcade épinglée")]
RECORD_FEATURED = ("troba_objecte", "vertadier", "memoria", "quiz_calandreta", "calandreta_golut", "que_ausisses",
                   "carta")
# Reglages de jeux modifiables pour un evenement : (jeu, cle, libelle, choix)
OVERRIDE_FIELDS = [
    ("calandreta_golut", "duration", "Calandreta golut · durée", "golut_durations"),
    ("que_ausisses", "count", "Qué ausisses ? · nombre de mots", "qa_counts"),
    ("que_ausisses", "word_seconds", "Qué ausisses ? · temps par mot", "qa_seconds"),
    ("carta", "count", "Ont es ? · nombre de lieux", "carta_counts"),
    ("carta", "round_seconds", "Ont es ? · temps par lieu", "carta_seconds"),
    ("troba_objecte", "count", "Tròba l'objècte · nombre d'objets", "troba_counts"),
    ("troba_objecte", "seconds", "Tròba l'objècte · temps par objet", "troba_seconds"),
    ("vertadier", "count", "Ven de l'occitan ? · nombre de mots", "question_counts"),
    ("quiz_calandreta", "count", "Quiz · nombre de questions", "question_counts"),
]
LABEL_GAMES = [("troba_objecte", "Tròba l'objècte"), ("calandreta_golut", "Calandreta golut"),
               ("que_ausisses", "Qué ausisses ?")]
# v1.92 : Memòria -- themes proposes ("all", "vilatges", "label:<id>") et tailles
MEMORIA_SIZES = (6, 12)


def memoria_theme_choices():
    """Tous les themes possibles de la Memòria (meme ceux pas encore jouables)."""
    from managers import label_manager
    out = [("all", "Totes los objèctes", None), ("vilatges", "Vilas e vilatges", None)]
    for label in label_manager.list_labels():
        out.append((f"label:{label['id']}", label["name_oc"], label["n_images"] or 0))
    return out

DEFAULT_OPTIONS = {
    "banner": True, "banner_text": "", "banner_color": "red",
    "games": [g for g, _ in EVENT_GAMES], "featured": "", "theme": "",
    "records": True, "records_diapo": True,
    "photos": "all", "fin_text": "",
    "overrides": {},
}


def now_text(now=None):
    return (now or datetime.datetime.now()).strftime(FMT)


def parse_dt(text):
    """« 2026-12-06T10:00 » (champ datetime-local) -> texte normalise, ou None."""
    for fmt in (FMT, "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(str(text or "").strip(), fmt).strftime(FMT)
        except ValueError:
            continue
    return None


def options_of(row):
    try:
        stored = json.loads(row["options"] or "{}")
    except (TypeError, ValueError):
        stored = {}
    opts = json.loads(json.dumps(DEFAULT_OPTIONS))
    if isinstance(stored, dict):
        opts.update({k: v for k, v in stored.items() if k in DEFAULT_OPTIONS})
    if opts["banner_color"] not in dict(BANNER_COLORS):
        opts["banner_color"] = "red"
    if opts["photos"] not in dict(PHOTO_MODES):
        opts["photos"] = "all"
    if not isinstance(opts["games"], list):
        opts["games"] = list(DEFAULT_OPTIONS["games"])
    if not isinstance(opts["overrides"], dict):
        opts["overrides"] = {}
    return opts


def status(row, now=None):
    """'active', 'upcoming' ou 'past'."""
    now = now_text(now)
    if row["manual"] == "stopped":
        return "past"
    if row["auto"]:
        if now < row["starts_at"]:
            return "upcoming"
        return "past" if now >= row["ends_at"] else "active"
    if row["manual"] == "started":
        return "active"
    return "past" if now >= row["ends_at"] else "upcoming"


def to_dict(row, now=None):
    if row is None:
        return None
    item = {k: row[k] for k in row.keys() if k != "options"}
    item.update(options_of(row))
    item["status"] = status(row, now)
    item["color_hex"] = dict(BANNER_COLORS)[item["banner_color"]]
    return item


def list_events(now=None):
    rows = get_db().execute("SELECT * FROM events ORDER BY starts_at, id").fetchall()
    return [to_dict(r, now) for r in rows]


def get(event_id, now=None):
    return to_dict(get_db().execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone(), now)


def active(now=None):
    for event in list_events(now):
        if event["status"] == "active":
            return event
    return None


def overlapping(starts_at, ends_at, auto=True, exclude_id=None, now=None):
    """Autre evenement pas encore passe dont les dates chevauchent [debut, fin[."""
    for event in list_events(now):
        if event["id"] == exclude_id or event["status"] == "past":
            continue
        if starts_at < event["ends_at"] and event["starts_at"] < ends_at:
            return event
        if event["status"] == "active" and not event["auto"] and auto and starts_at <= now_text(now) < ends_at:
            return event
    return None


def save(values, event_id=None, now=None):
    """Cree ou modifie. Renvoie (id, None) ou (None, message d'erreur)."""
    name = str(values.get("name") or "").strip()
    starts = parse_dt(values.get("starts_at"))
    ends = parse_dt(values.get("ends_at"))
    if not name:
        return None, "Le nom de l'événement est obligatoire."
    if not starts or not ends:
        return None, "Début et fin : date et heure attendues."
    if ends <= starts:
        return None, "La fin doit être après le début."
    auto = bool(values.get("auto"))
    other = overlapping(starts, ends, auto, exclude_id=event_id, now=now)
    if other:
        return None, f"Ces dates chevauchent l'événement « {other['name']} » : un seul événement à la fois."
    opts = clean_options(values.get("options") or {})
    db = get_db()
    if event_id is None:
        cur = db.execute(
            "INSERT INTO events (name, subtitle, starts_at, ends_at, auto, logo_filename, options) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (name, str(values.get("subtitle") or "").strip() or None, starts, ends, int(auto),
             values.get("logo_filename"), json.dumps(opts, ensure_ascii=False)))
        event_id = cur.lastrowid
    else:
        current = get(event_id, now)
        if current is None:
            return None, "Événement introuvable."
        logo = values.get("logo_filename") if "logo_filename" in values else current["logo_filename"]
        manual = current["manual"]
        if current["status"] == "past" and manual == "stopped" and ends > now_text(now):
            manual = ""  # dates repoussees : l'evenement redevient a venir
        db.execute("UPDATE events SET name = ?, subtitle = ?, starts_at = ?, ends_at = ?, auto = ?, manual = ?, "
                   "logo_filename = ?, options = ? WHERE id = ?",
                   (name, str(values.get("subtitle") or "").strip() or None, starts, ends, int(auto), manual, logo,
                    json.dumps(opts, ensure_ascii=False), event_id))
    db.commit()
    return event_id, None


def clean_options(raw):
    from managers import settings_manager
    opts = json.loads(json.dumps(DEFAULT_OPTIONS))
    for key in ("banner", "records", "records_diapo"):
        opts[key] = bool(raw.get(key))
    opts["banner_text"] = str(raw.get("banner_text") or "").strip()[:80]
    opts["fin_text"] = str(raw.get("fin_text") or "").strip()[:200]
    if raw.get("banner_color") in dict(BANNER_COLORS):
        opts["banner_color"] = raw["banner_color"]
    if raw.get("photos") in dict(PHOTO_MODES):
        opts["photos"] = raw["photos"]
    games = [g for g, _ in EVENT_GAMES if g in (raw.get("games") or [])]
    opts["games"] = games
    opts["featured"] = raw.get("featured") if raw.get("featured") in games and raw.get("featured") != "arcade" else ""
    opts["theme"] = raw.get("theme") if raw.get("theme") in settings_manager.TEMPLATES else ""
    choices = override_choices()
    overrides = {}
    for game, key, _, choice_key in OVERRIDE_FIELDS:
        value = (raw.get("overrides") or {}).get(game, {}).get(key)
        try:
            value = int(value)
        except (TypeError, ValueError):
            continue
        if value in choices[choice_key]:
            overrides.setdefault(game, {})[key] = value
    for game, _ in LABEL_GAMES:
        labels = (raw.get("overrides") or {}).get(game, {}).get("labels")
        if isinstance(labels, list) and labels:
            ids = [int(x) for x in labels if str(x).isdigit()]
            if ids:
                overrides.setdefault(game, {})["labels"] = ids
    memoria = (raw.get("overrides") or {}).get("memoria", {})
    themes = [t for t in memoria.get("themes") or []
              if t in ("all", "vilatges") or (str(t).startswith("label:") and str(t)[6:].isdigit())]
    if themes:
        overrides.setdefault("memoria", {})["themes"] = themes
    sizes = []
    for x in memoria.get("sizes") or []:
        try:
            if int(x) in MEMORIA_SIZES:
                sizes.append(int(x))
        except (TypeError, ValueError):
            continue
    if sizes and sorted(set(sizes)) != list(MEMORIA_SIZES):
        overrides.setdefault("memoria", {})["sizes"] = sorted(set(sizes))
    opts["overrides"] = overrides
    return opts


def override_choices():
    from managers import settings_manager as sm
    return {"golut_durations": sm.GOLUT_DURATION_CHOICES, "qa_counts": sm.QA_COUNT_CHOICES,
            "qa_seconds": sm.QA_SECONDS_CHOICES, "troba_counts": sm.TROBA_COUNT_CHOICES,
            "troba_seconds": sm.TROBA_SECONDS_CHOICES, "question_counts": sm.QUESTION_COUNT_CHOICES,
            "carta_counts": sm.CARTA_COUNT_CHOICES, "carta_seconds": sm.CARTA_SECONDS_CHOICES}


def start(event_id, now=None):
    """« Demarrer » a la main. Renvoie un message d'erreur ou None."""
    event = get(event_id, now)
    if event is None:
        return "Événement introuvable."
    current = active(now)
    if current and current["id"] != event_id:
        return f"« {current['name']} » est déjà en cours : le terminer d'abord."
    stamp = now_text(now)
    starts = min(event["starts_at"], stamp)
    ends = event["ends_at"] if event["ends_at"] > stamp else (
        (datetime.datetime.strptime(stamp, FMT) + datetime.timedelta(hours=8)).strftime(FMT))
    db = get_db()
    db.execute("UPDATE events SET manual = 'started', auto = 0, starts_at = ?, ends_at = ? WHERE id = ?",
               (starts, ends, event_id))
    db.commit()
    return None


def stop(event_id, now=None):
    """« Terminer maintenant »."""
    event = get(event_id, now)
    if event is None:
        return
    stamp = now_text(now)
    db = get_db()
    db.execute("UPDATE events SET manual = 'stopped', ends_at = ?, starts_at = MIN(starts_at, ?) WHERE id = ?",
               (min(event["ends_at"], stamp), stamp, event_id))
    db.commit()


def delete(event_id):
    db = get_db()
    db.execute("DELETE FROM events WHERE id = ?", (event_id,))
    db.execute("UPDATE scores SET event_id = NULL WHERE event_id = ?", (event_id,))
    db.commit()


def duplicate(event_id, now=None):
    """Meme fete l'annee suivante : memes reglages, dates + 1 an (ou + 1
    semaine si l'original est encore a venir). Renvoie l'id ou None."""
    event = get(event_id, now)
    if event is None:
        return None
    delta = datetime.timedelta(days=7 if event["status"] != "past" else 364)
    start_dt = datetime.datetime.strptime(event["starts_at"], FMT) + delta
    end_dt = datetime.datetime.strptime(event["ends_at"], FMT) + delta
    while overlapping(start_dt.strftime(FMT), end_dt.strftime(FMT), now=now):
        start_dt += datetime.timedelta(days=7)
        end_dt += datetime.timedelta(days=7)
    row = get_db().execute("SELECT options FROM events WHERE id = ?", (event_id,)).fetchone()
    db = get_db()
    cur = db.execute(
        "INSERT INTO events (name, subtitle, starts_at, ends_at, auto, logo_filename, options) VALUES (?, ?, ?, ?, 1, ?, ?)",
        (event["name"], event["subtitle"], start_dt.strftime(FMT), end_dt.strftime(FMT), event["logo_filename"],
         row["options"]))
    db.commit()
    return cur.lastrowid


def summary(event):
    """Bilan : parties jouees, recòrds, gagnants par jeu."""
    from managers import records_manager
    db = get_db()
    start = event["starts_at"].replace("T", " ")
    end = event["ends_at"].replace("T", " ")
    try:
        games = db.execute("SELECT COUNT(*) FROM stats_sessions WHERE started_at >= ? AND started_at < ?",
                           (start, end)).fetchone()[0]
    except Exception:  # pas encore de table de statistiques
        games = 0
    records = db.execute("SELECT COUNT(*) FROM scores WHERE event_id = ?", (event["id"],)).fetchone()[0]
    winners = []
    for board, label, _ in records_manager.BOARDS:
        top = records_manager.top(board, "event", limit=1, event_id=event["id"])
        if top:
            winners.append({"label": label, "initials": top[0]["initials"],
                            "score": top[0]["score_text"] or top[0]["score"]})
    return {"games": games, "records": records, "winners": winners}


def date_label(event):
    """« 6 – 8 de decembre » (occitan), pour le bandeau de la borne."""
    months = ["genièr", "febrièr", "març", "abril", "mai", "junh", "julhet", "agost", "setembre", "octòbre",
              "novembre", "decembre"]
    a = datetime.datetime.strptime(event["starts_at"], FMT)
    b = datetime.datetime.strptime(event["ends_at"], FMT)
    if b.time() == datetime.time(0, 0) and b.date() > a.date():
        b -= datetime.timedelta(minutes=1)
    de = lambda m: ("d'" if months[m - 1][0] in "aeiouò" else "de ") + months[m - 1]  # noqa: E731
    if a.date() == b.date():
        return f"{a.day} {de(a.month)}"
    if a.month == b.month and a.year == b.year:
        return f"{a.day} – {b.day} {de(b.month)}"
    return f"{a.day} {de(a.month)} – {b.day} {de(b.month)}"


# --- Export / import du contenu (sans les scores) ----------------------------

EXPORT_FIELDS = ("name", "subtitle", "starts_at", "ends_at", "auto", "logo_filename", "options")


def export_rows():
    rows = get_db().execute("SELECT * FROM events ORDER BY starts_at, id").fetchall()
    out = []
    for r in rows:
        item = {k: r[k] for k in EXPORT_FIELDS}
        item["options"] = options_of(r)
        out.append(item)
    return out


def import_rows_nocommit(db, items, logo_import=None):
    """Ajoute les evenements absents (meme nom et meme debut = doublon).
    Renvoie (ajoutes, ignores)."""
    added = skipped = 0
    existing = {(r["name"].casefold(), r["starts_at"]) for r in db.execute("SELECT name, starts_at FROM events")}
    for raw in items if isinstance(items, list) else []:
        if not isinstance(raw, dict):
            skipped += 1
            continue
        name = str(raw.get("name") or "").strip()
        starts, ends = parse_dt(raw.get("starts_at")), parse_dt(raw.get("ends_at"))
        if not name or not starts or not ends or ends <= starts or (name.casefold(), starts) in existing:
            skipped += 1
            continue
        opts = raw.get("options") if isinstance(raw.get("options"), dict) else {}
        merged = json.loads(json.dumps(DEFAULT_OPTIONS))
        merged.update({k: v for k, v in opts.items() if k in DEFAULT_OPTIONS})
        logo = logo_import(raw.get("logo_filename")) if logo_import and raw.get("logo_filename") else None
        db.execute("INSERT INTO events (name, subtitle, starts_at, ends_at, auto, logo_filename, options) "
                   "VALUES (?, ?, ?, ?, ?, ?, ?)",
                   (name, str(raw.get("subtitle") or "").strip() or None, starts, ends,
                    1 if raw.get("auto") in (1, True, "1") else 0, logo, json.dumps(merged, ensure_ascii=False)))
        existing.add((name.casefold(), starts))
        added += 1
    return added, skipped

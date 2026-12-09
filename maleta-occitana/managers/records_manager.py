"""v1.8 : recòrds -- scores du jour (« Uèi ») et de toujours (« De totjorn »).

Un recòrd = une partie finie dont le joueur a saisi ses initiales (jusqu'a 4
lettres). Classement : score decroissant, puis temps total le plus court
(somme des temps de reponse, pour departager deux joueurs), puis le plus
ancien. Les recòrds ne partent jamais dans l'export du contenu.
"""

import csv
import datetime
import io
import json
import os

import config
from db.database import get_db

TOP = 10
KEEP_DAYS = 730  # 2 ans, comme les statistiques

# Tableaux de recòrds : cle -> (libelle, jeu de Configuracion qui les active)
BOARDS = [
    ("troba_objecte", "Tròba l'objècte", "troba_objecte"),
    ("vertadier", "Ven de l'occitan ?", "vertadier"),
    ("quiz_calandreta", "Quiz · 1 jogador", "quiz_calandreta"),
    ("duel_occitan", "Quiz · Duèl (ganhaire)", "quiz_calandreta"),
    ("memoria_6", "Memòria · 6 parelhs", "memoria"),
    ("memoria_12", "Memòria · 12 parelhs", "memoria"),
    ("calandreta_golut", "Calandreta golut", "calandreta_golut"),
    ("que_ausisses", "Qué ausisses ?", "que_ausisses"),
    ("carta", "Ont es ?", "carta"),
]
BOARD_LABELS = {key: label for key, label, _ in BOARDS}
BOARD_SETTING = {key: game for key, _, game in BOARDS}
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
EMPTY_INITIALS = "???"


def today():
    return datetime.date.today().isoformat()


def clean_initials(text, banned=None):
    """Jusqu'a 4 lettres A-Z. v1.92 : les initiales refusees (liste de la
    page Recòrds) deviennent « ??? »."""
    letters = "".join(c for c in str(text or "").upper() if c in ALPHABET)[:4]
    if letters and letters in (get_settings()["banned"] if banned is None else banned):
        return EMPTY_INITIALS
    return letters or EMPTY_INITIALS


def _better_count(db, game, score, total_ms, day=None, event_id=None):
    where, args = "game = ? AND (score > ? OR (score = ? AND COALESCE(total_ms, 0) < ?))", [game, score, score, total_ms or 0]
    if day:
        where += " AND day = ?"
        args.append(day)
    if event_id:
        where += " AND event_id = ?"
        args.append(event_id)
    return db.execute(f"SELECT COUNT(*) FROM scores WHERE {where}", args).fetchone()[0]


def rank_of(game, score, total_ms, event_id=None):
    """(rang du jour -- ou de l'evenement --, rang de toujours) qu'aurait ce
    score -- 1 = meilleur."""
    db = get_db()
    first = (_better_count(db, game, score, total_ms, event_id=event_id) if event_id
             else _better_count(db, game, score, total_ms, today()))
    return (first + 1, _better_count(db, game, score, total_ms) + 1)


def qualifies(game, score, total_ms, event_id=None):
    """Un score entre au tableau s'il est dans le top 10 du jour (v1.92 : ou
    de l'evenement en cours)."""
    if game not in BOARD_LABELS or not score or score <= 0:
        return None
    day_rank, all_rank = rank_of(game, score, total_ms, event_id)
    if day_rank > TOP:
        return None
    return {"day_rank": day_rank, "all_rank": all_rank}


def add(game, initials, score, total_ms=None, score_text=None, event_id=None):
    db = get_db()
    cur = db.execute(
        "INSERT INTO scores (game, initials, score, total_ms, score_text, day, event_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (game, clean_initials(initials), int(score), int(total_ms) if total_ms is not None else None,
         score_text, today(), event_id))
    limit = (datetime.date.today() - datetime.timedelta(days=get_settings()["keep_days"])).isoformat()
    db.execute("DELETE FROM scores WHERE day < ?", (limit,))
    db.commit()
    return cur.lastrowid


def top(game, scope="day", limit=TOP, event_id=None):
    args = [game]
    where = "game = ?"
    if scope == "event":
        where += " AND event_id = ?"
        args.append(event_id)
    elif scope == "day":
        where += " AND day = ?"
        args.append(today())
    rows = get_db().execute(
        f"SELECT * FROM scores WHERE {where} ORDER BY score DESC, COALESCE(total_ms, 0) ASC, id ASC LIMIT ?",
        args + [limit]).fetchall()
    return [_row(r, i + 1) for i, r in enumerate(rows)]


def _row(row, rank):
    item = dict(row)
    item["rank"] = rank
    item["time_text"] = format_ms(row["total_ms"] or None)  # 0 = jeu chronometre : pas de temps
    return item


def format_ms(total_ms):
    if total_ms is None:
        return ""
    seconds = total_ms / 1000
    if seconds < 60:
        return f"{seconds:.1f} s".replace(".", ",")
    return f"{int(seconds // 60)} min {int(seconds % 60):02d}"


def delete(score_id):
    db = get_db()
    db.execute("DELETE FROM scores WHERE id = ?", (score_id,))
    db.commit()


def reset(games, scope="day"):
    db = get_db()
    marks = ",".join("?" for _ in games)
    if scope == "day":
        db.execute(f"DELETE FROM scores WHERE game IN ({marks}) AND day = ?", list(games) + [today()])
    else:
        db.execute(f"DELETE FROM scores WHERE game IN ({marks})", list(games))
    db.commit()


def boards_for_setting(game_id):
    """Tableaux geres par la rubrique d'un jeu (ex. Quiz : 1 jogador + Duèl)."""
    return [key for key, _, game in BOARDS if game == game_id]


# --- v1.92 : page de gestion (Configuracion > Recòrds) -----------------------

KEY_SETTINGS = "records_settings"
KEEP_CHOICES = [(30, "1 mois"), (182, "6 mois"), (365, "1 an"), (730, "2 ans")]
DEFAULT_BANNED = ["CACA", "PIPI", "CUL", "PET", "ZIZI", "ZOB", "CON", "CONS"]
PERIODS = [("today", "Aujourd'hui"), ("event", "Événement en cours"), ("week", "7 derniers jours"),
           ("month", "Ce mois"), ("range", "Du … au …"), ("all", "Tout")]
BACKUP_PREFIX = "records-sauvegarde-"
BACKUP_KEEP = 10
FIELDS = ("id", "game", "initials", "score", "total_ms", "score_text", "day", "created_at", "event_id")


def get_settings():
    try:
        stored = json.loads(get_db().execute(
            "SELECT value FROM settings WHERE key = ?", (KEY_SETTINGS,)).fetchone()["value"])
    except (TypeError, ValueError):
        stored = {}
    stored = stored if isinstance(stored, dict) else {}
    keep = stored.get("keep_days")
    banned = stored.get("banned")
    return {"keep_days": keep if keep in dict(KEEP_CHOICES) else KEEP_DAYS,
            "banned": [b for b in banned if isinstance(b, str)] if isinstance(banned, list) else list(DEFAULT_BANNED)}


def parse_banned(text):
    """« pipi, Caca ; cul » -> ["PIPI", "CACA", "CUL"] (lettres A-Z, 4 max)."""
    out = []
    for part in str(text or "").replace(";", ",").replace("\n", ",").split(","):
        letters = "".join(c for c in part.upper() if c in ALPHABET)[:4]
        if letters and letters not in out:
            out.append(letters)
    return out


def set_settings(keep_days=None, banned=None):
    current = get_settings()
    if keep_days in dict(KEEP_CHOICES):
        current["keep_days"] = keep_days
    if banned is not None:
        current["banned"] = list(banned)
    db = get_db()
    db.execute("INSERT INTO settings (key, value) VALUES (?, ?) "
               "ON CONFLICT(key) DO UPDATE SET value = excluded.value", (KEY_SETTINGS, json.dumps(current)))
    db.commit()
    purge()
    return current


def purge():
    limit = (datetime.date.today() - datetime.timedelta(days=get_settings()["keep_days"])).isoformat()
    db = get_db()
    removed = db.execute("DELETE FROM scores WHERE day < ?", (limit,)).rowcount
    db.commit()
    return removed


def period_range(period, start=None, end=None, event=None, now=None):
    """(premier jour, dernier jour) inclus, ou (None, None) pour tout."""
    day = now or datetime.date.today()
    if period == "today":
        return day.isoformat(), day.isoformat()
    if period == "week":
        return (day - datetime.timedelta(days=6)).isoformat(), day.isoformat()
    if period == "month":
        return day.replace(day=1).isoformat(), day.isoformat()
    if period == "event" and event:
        return str(event["starts_at"])[:10], str(event["ends_at"])[:10]
    if period == "range":
        def ok(text):
            try:
                return datetime.date.fromisoformat(str(text or "")).isoformat()
            except ValueError:
                return None
        first, last = ok(start), ok(end)
        if first and last and first > last:
            first, last = last, first
        return first, last
    return None, None


def _where(games=None, day_from=None, day_to=None, initials=None, ids=None):
    where, args = ["1 = 1"], []
    if games:
        where.append(f"game IN ({','.join('?' for _ in games)})")
        args += list(games)
    if day_from:
        where.append("day >= ?")
        args.append(day_from)
    if day_to:
        where.append("day <= ?")
        args.append(day_to)
    if initials:
        where.append("initials LIKE ?")
        args.append("%" + "".join(c for c in initials.upper() if c in ALPHABET + "?") + "%")
    if ids is not None:
        where.append(f"id IN ({','.join('?' for _ in ids) or 'NULL'})")
        args += [int(i) for i in ids]
    return " AND ".join(where), args


def search(games=None, day_from=None, day_to=None, initials=None, limit=500):
    """Recòrds filtres, du plus recent au plus ancien ; rang = place dans
    son jeu sur la periode (1 = meilleur)."""
    where, args = _where(games, day_from, day_to)
    rows = get_db().execute(
        f"SELECT * FROM scores WHERE {where} ORDER BY game, score DESC, COALESCE(total_ms, 0) ASC, id ASC",
        args).fetchall()
    ranks, items = {}, []
    for row in rows:
        ranks[row["game"]] = ranks.get(row["game"], 0) + 1
        item = _row(row, ranks[row["game"]])
        item["label"] = BOARD_LABELS.get(row["game"], row["game"])
        items.append(item)
    if initials:
        wanted = "".join(c for c in initials.upper() if c in ALPHABET + "?")
        items = [i for i in items if wanted in i["initials"]]
    items.sort(key=lambda i: (i["created_at"] or "", i["id"]), reverse=True)
    return items[:limit], len(items)


def summary(games=None, day_from=None, day_to=None, initials=None):
    items, total = search(games, day_from, day_to, initials, limit=100000)
    best = max(items, key=lambda i: (i["score"], -(i["total_ms"] or 0)), default=None)
    days = {}
    for item in items:
        days[item["day"]] = days.get(item["day"], 0) + 1
    return {"total": total, "days": sorted(days.items(), reverse=True), "best": best}


def count(games=None, day_from=None, day_to=None, ids=None):
    where, args = _where(games, day_from, day_to, ids=ids)
    return get_db().execute(f"SELECT COUNT(*) FROM scores WHERE {where}", args).fetchone()[0]


def _backup_dir():
    path = os.path.join(os.path.dirname(os.path.abspath(config.DATABASE_PATH)), "sauvegardes")
    os.makedirs(path, exist_ok=True)
    return path


def backup(rows, reason=""):
    """Sauvegarde les recòrds qui vont etre effaces (fichier JSON dans
    sauvegardes/, a cote des sauvegardes du contenu). Renvoie le nom."""
    if not rows:
        return None
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    name = f"{BACKUP_PREFIX}{stamp}.json"
    with open(os.path.join(_backup_dir(), name), "w", encoding="utf-8") as f:
        json.dump({"reason": reason, "rows": [{k: r[k] for k in FIELDS} for r in rows]}, f, ensure_ascii=False)
    names = sorted(n for n in os.listdir(_backup_dir()) if n.startswith(BACKUP_PREFIX))
    for old in names[:-BACKUP_KEEP]:
        os.remove(os.path.join(_backup_dir(), old))
    return name


def list_backups():
    out = []
    for name in sorted((n for n in os.listdir(_backup_dir()) if n.startswith(BACKUP_PREFIX)), reverse=True):
        try:
            with open(os.path.join(_backup_dir(), name), encoding="utf-8") as f:
                data = json.load(f)
            out.append({"name": name, "count": len(data.get("rows", [])), "reason": data.get("reason", ""),
                        "when": datetime.datetime.strptime(name[len(BACKUP_PREFIX):][:15], "%Y%m%d-%H%M%S")})
        except (OSError, ValueError):
            continue
    return out


def restore(name):
    """Remet les recòrds d'une sauvegarde (ceux deja presents sont ignores)."""
    if os.path.basename(name) != name or not name.startswith(BACKUP_PREFIX):
        return 0
    try:
        with open(os.path.join(_backup_dir(), name), encoding="utf-8") as f:
            rows = json.load(f).get("rows", [])
    except (OSError, ValueError):
        return 0
    db = get_db()
    added = 0
    for r in rows:
        try:
            added += db.execute(
                f"INSERT OR IGNORE INTO scores ({', '.join(FIELDS)}) VALUES ({', '.join('?' for _ in FIELDS)})",
                tuple(r.get(k) for k in FIELDS)).rowcount
        except Exception:  # ligne abimee : on passe
            continue
    db.commit()
    return added


def remove(games=None, day_from=None, day_to=None, ids=None, reason=""):
    """Efface (apres sauvegarde) ; renvoie (nombre, nom de la sauvegarde)."""
    where, args = _where(games, day_from, day_to, ids=ids)
    db = get_db()
    rows = db.execute(f"SELECT * FROM scores WHERE {where}", args).fetchall()
    name = backup(rows, reason)
    db.execute(f"DELETE FROM scores WHERE {where}", args)
    db.commit()
    return len(rows), name


def rename(ids, initials):
    import unicodedata
    plain = unicodedata.normalize("NFD", str(initials or "")).upper()
    letters = "".join(c for c in plain if c in ALPHABET)[:4] or EMPTY_INITIALS
    where, args = _where(ids=list(ids))
    db = get_db()
    changed = db.execute(f"UPDATE scores SET initials = ? WHERE {where}", [letters] + args).rowcount
    db.commit()
    return changed, letters


def export_csv(items):
    out = io.StringIO()
    writer = csv.writer(out, delimiter=";")
    writer.writerow(["jeu", "rang", "initiales", "score", "score affiché", "temps", "jour", "enregistré"])
    for i in items:
        writer.writerow([i["label"], i["rank"], i["initials"], i["score"], i["score_text"] or "",
                         i["time_text"], i["day"], i["created_at"]])
    return "\ufeff" + out.getvalue()

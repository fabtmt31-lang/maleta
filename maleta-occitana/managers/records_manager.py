"""v1.8 : recòrds -- scores du jour (« Uèi ») et de toujours (« De totjorn »).

Un recòrd = une partie finie dont le joueur a saisi ses initiales (jusqu'a 4
lettres). Classement : score decroissant, puis temps total le plus court
(somme des temps de reponse, pour departager deux joueurs), puis le plus
ancien. Les recòrds ne partent jamais dans l'export du contenu.
"""

import datetime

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
]
BOARD_LABELS = {key: label for key, label, _ in BOARDS}
BOARD_SETTING = {key: game for key, _, game in BOARDS}
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
EMPTY_INITIALS = "???"


def today():
    return datetime.date.today().isoformat()


def clean_initials(text):
    letters = "".join(c for c in str(text or "").upper() if c in ALPHABET)[:4]
    return letters or EMPTY_INITIALS


def _better_count(db, game, score, total_ms, day=None):
    where, args = "game = ? AND (score > ? OR (score = ? AND COALESCE(total_ms, 0) < ?))", [game, score, score, total_ms or 0]
    if day:
        where += " AND day = ?"
        args.append(day)
    return db.execute(f"SELECT COUNT(*) FROM scores WHERE {where}", args).fetchone()[0]


def rank_of(game, score, total_ms):
    """(rang du jour, rang de toujours) qu'aurait ce score -- 1 = meilleur."""
    db = get_db()
    return (_better_count(db, game, score, total_ms, today()) + 1, _better_count(db, game, score, total_ms) + 1)


def qualifies(game, score, total_ms):
    """Un score entre au tableau s'il est dans le top 10 du jour."""
    if game not in BOARD_LABELS or not score or score <= 0:
        return None
    day_rank, all_rank = rank_of(game, score, total_ms)
    if day_rank > TOP:
        return None
    return {"day_rank": day_rank, "all_rank": all_rank}


def add(game, initials, score, total_ms=None, score_text=None):
    db = get_db()
    cur = db.execute(
        "INSERT INTO scores (game, initials, score, total_ms, score_text, day) VALUES (?, ?, ?, ?, ?, ?)",
        (game, clean_initials(initials), int(score), int(total_ms) if total_ms is not None else None,
         score_text, today()))
    limit = (datetime.date.today() - datetime.timedelta(days=KEEP_DAYS)).isoformat()
    db.execute("DELETE FROM scores WHERE day < ?", (limit,))
    db.commit()
    return cur.lastrowid


def top(game, scope="day", limit=TOP):
    args = [game]
    where = "game = ?"
    if scope == "day":
        where += " AND day = ?"
        args.append(today())
    rows = get_db().execute(
        f"SELECT * FROM scores WHERE {where} ORDER BY score DESC, COALESCE(total_ms, 0) ASC, id ASC LIMIT ?",
        args + [limit]).fetchall()
    return [_row(r, i + 1) for i, r in enumerate(rows)]


def _row(row, rank):
    item = dict(row)
    item["rank"] = rank
    item["time_text"] = format_ms(row["total_ms"])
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

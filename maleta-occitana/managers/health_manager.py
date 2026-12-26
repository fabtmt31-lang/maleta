"""Tableau de bord de l'admin (v1.98) : etat de chaque jeu et « Santat de la
borna » -- ce qu'il faut regarder avant d'ouvrir le stand.

Chaque point : {"level": "warn" | "ok", "title", "text", "action", "endpoint",
"args", "post"}. Les seuils des jeux sont ceux du kiosque (game_controller) :
un jeu sous le seuil affiche un message au visiteur au lieu de se lancer.
"""

import datetime
import os

import config
from managers import (carta_manager, content_transfer, escota_manager, label_manager, mediatheque_manager,
                      object_manager, quiz_manager, ressorsas_manager, settings_manager, update_manager, vertadier_manager,
                      village_manager)

DISK_FREE_MIN = 2 * 1024 ** 3
BACKUP_OLD_DAYS = 30


def _count(n, one, many):
    return f"{n} {one if n < 2 else many}"


def games(controller):
    """Les jeux, dans l'ordre du menu : {id, label, enabled, count, playable,
    need, endpoint}. `need` : ce qu'il manque pour jouer."""
    from managers.game_controller import CARTA_MIN_TYPES, GOLUT_MIN_DRAWINGS, MENU_ACTIVITIES, QA_CHOICES
    ui = settings_manager.get_ui_settings()
    settings = settings_manager.get_game_settings()

    def chosen(rows, game_id):
        """Seulement les etiquettes choisies dans les reglages du jeu."""
        rows = [dict(r) for r in rows]
        ids = label_manager.existing_ids(settings[game_id]["labels"])
        if not ids:
            return rows
        allowed = label_manager.object_ids_with_labels(ids)
        return [r for r in rows if r["id"] in allowed]

    objects = object_manager.list_objects(only_active=True)
    tagged = object_manager.list_objects_with_tag(only_active=True)
    troba = len(chosen(tagged, "troba_objecte"))
    words = len(vertadier_manager.list_words(only_active=True))
    questions = len(quiz_manager.list_questions(only_active=True))
    themes = len(controller._memoria_themes(apply_event=False))
    villages = len(village_manager.list_villages(only_active=True))
    drawings = len(chosen(object_manager.list_game_drawings(), "calandreta_golut"))
    nfc = settings["que_ausisses"]["mode"] == "nfc"
    qa = len([o for o in chosen(tagged if nfc else objects, "que_ausisses")
              if o["audio_filename"] and (nfc or o["image_filename"])])
    qa_need = 2 if nfc else QA_CHOICES
    carta_manager.ensure_seeded()
    carta = len(carta_manager.playable_types())
    escota = len(escota_manager.kiosk_items())
    ressorsas = len(ressorsas_manager.kiosk_items())

    rows = {
        "troba_objecte": (_count(troba, "objet avec tag", "objets avec tag"), troba >= 1,
                          "au moins 1 objet actif avec un tag NFC", "admin.objects_list"),
        "vertadier": (_count(words, "mot", "mots"), words >= 1, "au moins 1 mot actif", "admin.vertadier_list"),
        "memoria": (f"{_count(themes, 'thème', 'thèmes')} · {_count(villages, 'vilatge', 'vilatges')}", themes >= 1,
                    f"au moins {config.MEMORIA_PAIR_COUNT_SMALL} objets avec image, ou autant de vilatges",
                    "admin.objects_list"),
        "quiz_calandreta": (f"{_count(questions, 'question', 'questions')} · 1 ou 2 joueurs", questions >= 1,
                            "au moins 1 question active", "admin.quiz_list"),
        "calandreta_golut": (_count(drawings, "dessin", "dessins"), drawings >= GOLUT_MIN_DRAWINGS,
                             f"au moins {GOLUT_MIN_DRAWINGS} dessins pour les jeux", "admin.objects_list"),
        "que_ausisses": (_count(qa, "objet avec son", "objets avec son"), qa >= qa_need,
                         f"au moins {qa_need} objets avec un son et " + ("un tag NFC" if nfc else "une image"),
                         "admin.objects_list"),
        "carta": (_count(carta, "type de lieu jouable", "types de lieux jouables"), carta >= CARTA_MIN_TYPES,
                  f"au moins {CARTA_MIN_TYPES} types de lieux placés, avec une phrase", "admin.carta_points"),
        "escota_occitan": (_count(escota, "son ou vidéo", "sons et vidéos"), escota >= 1,
                           "au moins 1 son ou 1 vidéo", "admin.escota_list"),
        "anar_mai_luenh": (_count(ressorsas, "ressource", "ressources"), ressorsas >= 1,
                           "au moins 1 ressource visible", "admin.ressorsas_list"),
    }
    if config.WEB_MODE:
        del rows["troba_objecte"]  # pas de lecteur NFC en ligne
    labels = {a["id"]: a["label_oc"] for a in MENU_ACTIVITIES}
    out = []
    for game_id in [g for g in ui["order"] if g in rows] + [g for g in rows if g not in ui["order"]]:
        count, playable, need, endpoint = rows[game_id]
        out.append({"id": game_id, "label": labels.get(game_id, game_id), "enabled": game_id not in ui["hidden"],
                    "count": count, "playable": playable, "need": need, "endpoint": endpoint})
    return out


def missing_files():
    """Fichiers cites par le contenu actif mais absents du disque :
    [(titre, noms, endpoint)]."""
    def absent(folder, name):
        return bool(name) and not os.path.isfile(os.path.join(folder, name))

    from managers import media_manager
    out = []
    objects = [o["name_oc"] for o in object_manager.list_objects(only_active=True)
               if absent(config.OBJECT_IMAGES_DIR, o["image_filename"])
               or absent(config.OBJECT_AUDIO_DIR, o["audio_filename"])
               or absent(config.OBJECT_DRAWINGS_DIR, o["drawing_filename"])]
    # En ligne : ni diaporama ni page « Cadre fotó & vidèo ».
    media = [] if config.WEB_MODE else [
             m["caption"] or m["filename"] for m in media_manager.list_media()
             if m["active"] and absent(config.MEDIA_LIBRARY_DIR, m["filename"])]
    escota = [i["title"] for i in escota_manager.kiosk_items()
              if absent(config.ESCOTA_DIR, os.path.basename(i["url"]))]
    for title, names, endpoint in (("Objèctes", objects, "admin.objects_list"),
                                   ("Fotos & vidèos", media, "admin.media_list"),
                                   ("Escota occitan", escota, "admin.escota_list")):
        if names:
            out.append((title, names, endpoint))
    return out


def _names(names, limit=3):
    return ", ".join(names[:limit]) + (f" et {len(names) - limit} de plus" if len(names) > limit else "")


def report(game_rows, nfc, demo=False, now=None):
    """Les points a regarder d'abord, puis ce qui va bien."""
    now = now or datetime.datetime.now()
    items = []

    def add(level, title, text, action="", endpoint=None, post=False, **args):
        items.append({"level": level, "title": title, "text": text, "action": action, "endpoint": endpoint,
                      "args": args, "post": post})

    for game in game_rows:
        if game["enabled"] and not game["playable"]:
            add("warn", game["label"], f"dans le menu, mais pas jouable : il faut {game['need']}", "Compléter",
                game["endpoint"])
    if any(g["id"] == "carta" and g["enabled"] and g["playable"] for g in game_rows):
        silent = len(carta_manager.silent_phrases())
        if silent:
            add("warn", "Ont es ?", _count(silent, "phrase sans enregistrement : elle s'affiche à l'écrit, sans voix",
                                           "phrases sans enregistrement : elles s'affichent à l'écrit, sans voix"),
                "Enregistrer", "admin.carta_types")
    for title, names, endpoint in missing_files():
        add("warn", title, f"fichier introuvable sur le disque : {_names(names)}", "Corriger", endpoint)
    if not demo and not config.WEB_MODE:  # le site a ses comptes et sa mise a jour
        if settings_manager.get_admin_pin() == "1234":
            add("warn", "Code admin", "c'est encore le code d'origine", "Changer le code", "admin.config_home")
        state = update_manager.read_state()
        if state and state.get("interrupted"):
            add("warn", "Mise à jour", "la dernière a été interrompue avant la fin", "Relancer", "admin.update_page")

    # Materiel et sauvegarde : toujours affiches, en alerte ou non.
    if config.WEB_MODE:
        pass
    elif nfc["kind"] == "simulated":
        add("ok", "Lector NFC", "simulé (pas de lecteur réel dans cette version)")
    else:
        add("ok" if nfc["connected"] else "warn", "Lector NFC", nfc["message"])
    disk = mediatheque_manager.disk_usage()
    size = mediatheque_manager.format_bytes
    low = disk["free_bytes"] < DISK_FREE_MIN
    add("warn" if low else "ok", "Espace disque",
        f"{size(disk['free_bytes'])} libres sur {size(disk['total_bytes'])}" + (" : bientôt plein" if low else ""),
        "Faire de la place" if low else "Mediatèca", "admin.mediatheque")
    backups = content_transfer.list_backups()
    if not backups:
        add("warn", "Sauvegarde du contenu", "aucune pour l'instant", "Sauvegarder", "admin.backup_now", post=True)
    else:
        last = backups[0]
        days = (now.date() - last["date"].date()).days
        when = {0: "aujourd'hui", 1: "hier"}.get(days, f"il y a {days} jours")
        add("warn" if days > BACKUP_OLD_DAYS else "ok", "Sauvegarde du contenu",
            f"{when} à {last['date']:%H:%M} · {size(last['size'])}" + ("" if last["media"] else " · sans les médias"),
            "Sauvegarder", "admin.backup_now", post=True)
    return sorted(items, key=lambda i: i["level"] != "warn")

"""La Maleta Occitana -- version web (serveur).

Lance par le service systemd « maleta-web » (installe par deploy/install.sh) :
    MALETA_WEB=1 MALETA_DATA_DIR=/var/lib/maleta-web python3 run_web.py
Ecoute sur MALETA_WEB_HOST:MALETA_WEB_PORT (127.0.0.1:8005 par defaut),
derriere le serveur web (nginx) qui fait le HTTPS.

Comptes de l'administration (/gestion) :
    python3 run_web.py compte ajouter <identifiant>    (demande le mot de passe)
    python3 run_web.py compte liste
    python3 run_web.py compte supprimer <identifiant>
"""

import getpass
import os
import signal
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.environ.get("MALETA_APP_DIR") or os.path.join(os.path.dirname(HERE), "maleta-occitana")
if not os.path.isdir(APP_DIR):
    APP_DIR = os.path.join(HERE, "maleta-occitana")
os.environ["MALETA_WEB"] = "1"
sys.path.insert(0, HERE)
sys.path.insert(0, APP_DIR)


def accounts_command(args):
    import logging
    logging.disable(logging.INFO)
    from app import create_app
    from maleta_web import accounts
    app, _ = create_app()
    with app.app_context():
        if args[:1] == ["liste"]:
            names = accounts.list_usernames()
            print("\n".join(names) if names else "(aucun compte)")
            return 0
        if len(args) == 2 and args[0] == "supprimer":
            print("Compte supprimé." if accounts.delete(args[1]) else "Compte introuvable.")
            return 0
        if len(args) == 2 and args[0] == "ajouter":
            username = args[1].strip().lower()
            password = os.environ.get("MALETA_NOUVEAU_MOT_DE_PASSE")
            if password is None:
                password = getpass.getpass("Mot de passe (12 caractères minimum) : ")
                if getpass.getpass("Encore une fois : ") != password:
                    print("Les deux mots de passe sont différents.")
                    return 1
            try:
                accounts.set_password(username, password)
            except ValueError as error:
                print(error)
                return 1
            print(f"Compte « {username} » enregistré.")
            return 0
    print(__doc__)
    return 1


def main():
    if sys.argv[1:2] == ["compte"]:
        sys.exit(accounts_command(sys.argv[2:]))
    signal.signal(signal.SIGTERM, lambda signum, frame: os._exit(0))
    from app import create_app
    app, socketio = create_app()
    host = os.environ.get("MALETA_WEB_HOST", "127.0.0.1")
    port = int(os.environ.get("MALETA_WEB_PORT", "8005"))
    print(f"La Maleta en linha : http://{host}:{port}/ (admin : /gestion)", flush=True)
    socketio.run(app, host=host, port=port, debug=False, allow_unsafe_werkzeug=True)


if __name__ == "__main__":
    main()

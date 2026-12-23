"""Beginner-friendly local launcher and terminal-only HR account setup."""
import argparse
from getpass import getpass
from pathlib import Path
import sys
import threading
import webbrowser

from sqlalchemy import select, func, update, delete
from sqlalchemy.exc import SQLAlchemyError
import uvicorn

from database import get_engine, metadata
from portal_models import users, sessions
from portal_auth import create_user, passwords


def choose_password():
    while True:
        first = getpass("Choose a portal password (at least 12 characters; typing stays hidden): ")
        second = getpass("Type that password again: ")
        if first != second:
            print("The passwords did not match. Try again.")
        elif not 12 <= len(first) <= 256:
            print("Use between 12 and 256 characters.")
        else:
            return first


def main():
    parser = argparse.ArgumentParser(description="Start your WorkMind employee portal")
    parser.add_argument("--setup-only", action="store_true")
    parser.add_argument("--reset-password", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--env-file", help="Load a separate configuration, for example .env.cloud")
    args = parser.parse_args()
    if args.env_file:
        from dotenv import load_dotenv
        if not Path(args.env_file).is_file():
            print("The selected environment file does not exist.")
            return 1
        load_dotenv(args.env_file, override=True, interpolate=False)
    engine = None
    try:
        engine = get_engine()
        metadata.create_all(engine)
        print("MySQL connected. Your employee records are ready.")
        if args.reset_password:
            email = input("Portal login email: ").strip().lower()
            with engine.connect() as connection:
                user_id = connection.execute(select(users.c.id).where(users.c.email == email)).scalar_one_or_none()
            if user_id is None:
                print("No portal account uses that email.")
                return 1
            password = choose_password()
            with engine.begin() as connection:
                connection.execute(update(users).where(users.c.id == user_id).values(password_hash=passwords.hash(password)))
                connection.execute(delete(sessions).where(sessions.c.user_id == user_id))
            print("Password updated. Previous sessions have been signed out.")
            return 0
        with engine.connect() as connection:
            count = connection.execute(select(func.count()).select_from(users)).scalar_one()
        if count == 0:
            print("\nFirst-time setup: create YOUR HR portal login.")
            print("This is separate from your MySQL password. No email will be sent.")
            name = input("Your display name: ").strip()
            email = input("Your login email: ").strip()
            create_user(engine, name, email, choose_password())
            print("Your HR account has been created. Use it on the login page.")
        if args.setup_only:
            return 0
        if not (Path(__file__).parent / "frontend" / "dist" / "index.html").exists():
            print("Website build missing. In the frontend folder run: npm install, then npm run build.")
            return 1
    except (ValueError, SQLAlchemyError):
        print("Setup could not finish. Check your entries, .env settings, and that MySQL is running.")
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nSetup cancelled. Run this command again when ready.")
        return 1
    finally:
        if engine is not None:
            engine.dispose()
    print("\nOpen http://127.0.0.1:8000 in your browser.")
    print("Keep this terminal open. Press Ctrl+C to stop the portal.\n")
    if not args.no_browser:
        timer = threading.Timer(2, lambda: webbrowser.open("http://127.0.0.1:8000"))
        timer.daemon = True
        timer.start()
    uvicorn.run("portal_api:app", host="127.0.0.1", port=8000, access_log=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())

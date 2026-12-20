"""Crée de manière idempotente le premier administrateur SageCare."""

from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from apps.backend.app.schemas.user import UserCreate  # noqa: E402
from apps.backend.app.services.user_service import (  # noqa: E402
    EmailAlreadyExistsError,
    WeakPasswordError,
    create_user,
)
from database.models import UserRole  # noqa: E402
from database.session import SessionLocal  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email", required=True)
    parser.add_argument("--first-name", required=True)
    parser.add_argument("--last-name", required=True)
    return parser.parse_args()


def read_password() -> str:
    from_environment = os.getenv("INITIAL_ADMIN_PASSWORD")
    if from_environment:
        return from_environment
    password = getpass.getpass("Mot de passe administrateur : ")
    confirmation = getpass.getpass("Confirmer le mot de passe : ")
    if password != confirmation:
        raise ValueError("Les mots de passe ne correspondent pas.")
    return password


def main() -> int:
    args = parse_args()
    try:
        payload = UserCreate(
            email=args.email,
            password=read_password(),
            first_name=args.first_name,
            last_name=args.last_name,
            role=UserRole.ADMIN,
        )
        with SessionLocal.begin() as session:
            user = create_user(session, payload, force_verified=True)
        print(f"Administrateur créé : public_id={user.public_id} email={user.email}")
        return 0
    except EmailAlreadyExistsError:
        print("Création refusée : un utilisateur avec cet email existe déjà.", file=sys.stderr)
        return 2
    except (ValueError, WeakPasswordError) as error:
        print(f"Création refusée : {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

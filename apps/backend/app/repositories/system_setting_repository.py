"""Accès aux paramètres système, sans déchiffrement."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from database.models import SystemSetting


def get_by_key(session: Session, key: str) -> SystemSetting | None:
    return session.scalar(select(SystemSetting).where(SystemSetting.key == key))


def upsert(session: Session, key: str, encrypted_value: str, updated_by_id: int | None):
    setting = get_by_key(session, key)
    if setting is None:
        setting = SystemSetting(
            key=key, encrypted_value=encrypted_value, updated_by_id=updated_by_id
        )
        session.add(setting)
    else:
        setting.encrypted_value = encrypted_value
        setting.updated_by_id = updated_by_id
    session.flush()
    return setting

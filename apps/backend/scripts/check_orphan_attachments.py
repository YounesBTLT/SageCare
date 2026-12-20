"""Rapport en lecture seule sur la cohérence des pièces jointes."""

from collections import Counter
from pathlib import Path
from sqlalchemy import select
from apps.backend.app.core.config import settings
from database.models import TicketAttachment
from database.session import SessionLocal


def main() -> int:
    root = settings.attachments_storage_path.resolve()
    with SessionLocal() as session:
        records = list(session.execute(select(TicketAttachment)).scalars())
    by_path = {item.storage_path: item for item in records}
    disk_paths = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*") if path.is_file() and path.name != ".gitkeep" and not path.name.endswith(".part")
    } if root.exists() else set()
    missing = [item.storage_path for item in records if item.storage_path not in disk_paths]
    orphan = sorted(disk_paths - set(by_path))
    inactive_present = [item.storage_path for item in records if not item.is_active and item.storage_path in disk_paths]
    hashes = Counter(item.sha256 for item in records)
    duplicates = sorted(value for value, count in hashes.items() if count > 1)
    print("[attachments-audit] Rapport en lecture seule")
    print(f"[attachments-audit] enregistrements={len(records)} fichiers={len(disk_paths)}")
    print(f"[attachments-audit] fichiers_sans_enregistrement={len(orphan)}")
    print(f"[attachments-audit] enregistrements_sans_fichier={len(missing)}")
    print(f"[attachments-audit] fichiers_inactifs_conserves={len(inactive_present)}")
    print(f"[attachments-audit] hashes_dupliques={len(duplicates)}")
    return 1 if orphan or missing else 0


if __name__ == "__main__":
    raise SystemExit(main())

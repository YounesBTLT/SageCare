"""Stockage local sécurisé, remplaçable ultérieurement par un object store."""

import hashlib
import zipfile
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID
from fastapi import UploadFile
from apps.backend.app.core.config import settings

CHUNK_SIZE = 1024 * 1024


class FileStorageError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message); self.code, self.message = code, message


@dataclass(frozen=True)
class StoredFileResult:
    original_filename: str
    stored_filename: str
    storage_path: str
    mime_type: str
    extension: str
    size_bytes: int
    sha256: str


def _validated_name(filename: str | None) -> tuple[str, str]:
    if not filename or filename in {".", ".."} or Path(filename).name != filename or "/" in filename or "\\" in filename:
        raise FileStorageError("UNSAFE_FILENAME", "Nom de fichier non sécurisé")
    if len(filename) > 255: raise FileStorageError("UNSAFE_FILENAME", "Nom de fichier trop long")
    extension = Path(filename).suffix.lower()
    if extension not in settings.allowed_attachment_extension_set:
        raise FileStorageError("INVALID_ATTACHMENT_TYPE", "Extension de fichier interdite")
    return filename, extension


def _validate_content(extension: str, mime_type: str, first_chunk: bytes) -> None:
    mime_type = (mime_type or "").split(";", 1)[0].strip().lower()
    if mime_type not in settings.allowed_attachment_mime_type_set:
        raise FileStorageError("INVALID_ATTACHMENT_TYPE", "Type MIME interdit")
    expected_mimes = {
        ".pdf": {"application/pdf"}, ".png": {"image/png"},
        ".jpg": {"image/jpeg"}, ".jpeg": {"image/jpeg"},
        ".txt": {"text/plain"}, ".log": {"text/plain"},
        ".csv": {"text/csv", "text/plain"},
        ".docx": {"application/vnd.openxmlformats-officedocument.wordprocessingml.document"},
        ".xlsx": {"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"},
    }
    if mime_type not in expected_mimes[extension]:
        raise FileStorageError("INVALID_ATTACHMENT_TYPE", "Extension et type MIME incohérents")
    signatures = {".pdf": b"%PDF-", ".png": b"\x89PNG\r\n\x1a\n", ".jpg": b"\xff\xd8\xff", ".jpeg": b"\xff\xd8\xff", ".docx": b"PK\x03\x04", ".xlsx": b"PK\x03\x04"}
    if extension in signatures and not first_chunk.startswith(signatures[extension]):
        raise FileStorageError("INVALID_ATTACHMENT_TYPE", "Signature de fichier invalide")
    if extension in {".txt", ".log", ".csv"} and b"\x00" in first_chunk:
        raise FileStorageError("INVALID_ATTACHMENT_TYPE", "Contenu binaire interdit")


def _validate_office_container(extension: str, path: Path) -> None:
    """Distingue réellement DOCX et XLSX, qui partagent la signature ZIP."""
    if extension not in {".docx", ".xlsx"}:
        return
    expected_directory = "word/" if extension == ".docx" else "xl/"
    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            valid = "[Content_Types].xml" in names and any(
                name.startswith(expected_directory) for name in names
            )
    except (OSError, zipfile.BadZipFile):
        valid = False
    if not valid:
        raise FileStorageError(
            "INVALID_ATTACHMENT_TYPE",
            "Le contenu du document ne correspond pas à son extension",
        )


def _safe_path(relative_path: str) -> Path:
    root = settings.attachments_storage_path.resolve()
    candidate = (root / relative_path).resolve()
    if root != candidate and root not in candidate.parents:
        raise FileStorageError("UNSAFE_FILENAME", "Chemin de stockage invalide")
    return candidate


async def save_file(upload_file: UploadFile, ticket_public_id: UUID, attachment_public_id: UUID) -> StoredFileResult:
    original, extension = _validated_name(upload_file.filename)
    mime_type = (upload_file.content_type or "").split(";", 1)[0].strip().lower()
    relative_dir = str(ticket_public_id)
    stored_filename = f"{attachment_public_id}{extension}"
    relative_path = f"{relative_dir}/{stored_filename}"
    final_path = _safe_path(relative_path)
    partial_path = final_path.with_suffix(final_path.suffix + ".part")
    final_path.parent.mkdir(parents=True, exist_ok=True)
    digest, size, first = hashlib.sha256(), 0, True
    try:
        with partial_path.open("xb") as destination:
            while chunk := await upload_file.read(CHUNK_SIZE):
                if first:
                    _validate_content(extension, mime_type, chunk)
                    first = False
                size += len(chunk)
                if size > settings.max_attachment_size_mb * 1024 * 1024:
                    raise FileStorageError("ATTACHMENT_TOO_LARGE", "Pièce jointe trop volumineuse")
                digest.update(chunk); destination.write(chunk)
        if first: raise FileStorageError("INVALID_ATTACHMENT_TYPE", "Fichier vide interdit")
        _validate_office_container(extension, partial_path)
        partial_path.replace(final_path)
    except Exception:
        partial_path.unlink(missing_ok=True)
        final_path.unlink(missing_ok=True)
        raise
    return StoredFileResult(original, stored_filename, relative_path, mime_type, extension, size, digest.hexdigest())


def open_file(storage_path: str) -> Path:
    path = _safe_path(storage_path)
    if not path.is_file(): raise FileStorageError("ATTACHMENT_STORAGE_ERROR", "Fichier physique introuvable")
    return path


def delete_file(storage_path: str) -> None:
    _safe_path(storage_path).unlink(missing_ok=True)


def file_exists(storage_path: str) -> bool:
    return _safe_path(storage_path).is_file()

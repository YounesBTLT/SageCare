"""Tests unitaires du stockage local sécurisé."""

import asyncio
from io import BytesIO
from uuid import uuid4
import zipfile
import pytest
from starlette.datastructures import Headers, UploadFile
from apps.backend.app.core.config import settings
from apps.backend.app.services.file_storage_service import FileStorageError, delete_file, open_file, save_file


def upload(name, content, mime):
    return UploadFile(BytesIO(content), filename=name, headers=Headers({"content-type": mime}))


def test_pdf_is_stored_with_generated_path_and_sha256(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    ticket_id, attachment_id = uuid4(), uuid4()
    result = asyncio.run(save_file(upload("preuve.pdf", b"%PDF-1.4\ncontent", "application/pdf"), ticket_id, attachment_id))
    assert result.original_filename == "preuve.pdf"
    assert result.stored_filename == f"{attachment_id}.pdf"
    assert result.storage_path == f"{ticket_id}/{attachment_id}.pdf"
    assert len(result.sha256) == 64 and open_file(result.storage_path).is_file()
    delete_file(result.storage_path)


@pytest.mark.parametrize(
    ("name", "content", "mime"),
    [
        ("capture.png", b"\x89PNG\r\n\x1a\ncontent", "image/png"),
        ("capture.jpg", b"\xff\xd8\xffcontent", "image/jpeg"),
    ],
)
def test_allowed_images_are_stored(tmp_path, monkeypatch, name, content, mime) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    result = asyncio.run(save_file(upload(name, content, mime), uuid4(), uuid4()))
    assert result.original_filename == name
    assert open_file(result.storage_path).read_bytes() == content


def test_png_1_1_mb_is_accepted(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    target_size = round(1.1 * 1024 * 1024)
    content = b"\x89PNG\r\n\x1a\n" + b"x" * (target_size - 8)
    result = asyncio.run(save_file(upload("capture.png", content, "image/png"), uuid4(), uuid4()))
    assert result.size_bytes == target_size


def test_exactly_15_mb_is_accepted_and_one_extra_byte_is_rejected(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    monkeypatch.setattr(settings, "max_attachment_size_mb", 15)
    exact = 15 * 1024 * 1024
    result = asyncio.run(save_file(upload("exact.txt", b"x" * exact, "text/plain"), uuid4(), uuid4()))
    assert result.size_bytes == exact
    with pytest.raises(FileStorageError) as error:
        asyncio.run(save_file(upload("too-large.txt", b"x" * (exact + 1), "text/plain"), uuid4(), uuid4()))
    assert error.value.code == "ATTACHMENT_TOO_LARGE"


def office_file(directory: str) -> bytes:
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types />")
        archive.writestr(f"{directory}/document.xml", "<document />")
    return buffer.getvalue()


def test_office_extension_must_match_container(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    with pytest.raises(FileStorageError) as error:
        asyncio.run(save_file(upload(
            "faux.docx",
            office_file("xl"),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ), uuid4(), uuid4()))
    assert error.value.code == "INVALID_ATTACHMENT_TYPE"
    assert not [path for path in tmp_path.rglob("*") if path.is_file()]


@pytest.mark.parametrize("name", ["../secret.pdf", "folder/file.pdf", "C:\\secret.pdf"])
def test_path_traversal_is_rejected(tmp_path, monkeypatch, name) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    with pytest.raises(FileStorageError) as error:
        asyncio.run(save_file(upload(name, b"%PDF-x", "application/pdf"), uuid4(), uuid4()))
    assert error.value.code == "UNSAFE_FILENAME"


def test_executable_extension_is_rejected(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    with pytest.raises(FileStorageError):
        asyncio.run(save_file(upload("virus.exe", b"MZ", "application/octet-stream"), uuid4(), uuid4()))


def test_invalid_signature_is_rejected_and_partial_removed(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    with pytest.raises(FileStorageError):
        asyncio.run(save_file(upload("fake.pdf", b"not-a-pdf", "application/pdf"), uuid4(), uuid4()))
    assert not list(tmp_path.rglob("*.part")) and not [p for p in tmp_path.rglob("*") if p.is_file()]


def test_size_limit_removes_partial_file(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "attachments_storage_path", tmp_path)
    monkeypatch.setattr(settings, "max_attachment_size_mb", 1)
    with pytest.raises(FileStorageError) as error:
        asyncio.run(save_file(upload("large.txt", b"x" * (1024 * 1024 + 1), "text/plain"), uuid4(), uuid4()))
    assert error.value.code == "ATTACHMENT_TOO_LARGE"
    assert not [p for p in tmp_path.rglob("*") if p.is_file()]

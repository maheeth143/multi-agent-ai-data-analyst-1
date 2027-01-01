"""Safe local storage for uploaded CSV and XLSX datasets."""

from __future__ import annotations

import hashlib
import os
import tempfile
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePath
from typing import BinaryIO

from backend.app.upload_policy import MAX_FILE_SIZE_BYTES, validate_upload_metadata

CHUNK_SIZE = 64 * 1024
MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024


class DatasetStorageError(ValueError):
    """Raised when an uploaded dataset cannot be safely stored."""


@dataclass(frozen=True)
class StoredDataset:
    """Metadata for a stored upload; the source filename is never used as a path."""

    dataset_id: str
    original_filename: str
    stored_path: Path
    size_bytes: int
    sha256: str
    extension: str

    def to_dict(self) -> dict[str, str | int]:
        return {
            "dataset_id": self.dataset_id,
            "original_filename": self.original_filename,
            "size_bytes": self.size_bytes,
            "sha256": self.sha256,
            "extension": self.extension,
        }


def _validate_file_content(path: Path, extension: str) -> None:
    """Perform bounded format checks without extracting archive contents."""
    if extension == ".csv":
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as stream:
                sample = stream.read(8192)
        except UnicodeDecodeError as exc:
            raise DatasetStorageError("CSV must use UTF-8 encoding.") from exc

        if not sample.strip():
            raise DatasetStorageError("CSV file is empty.")

        return

    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            required = {"[Content_Types].xml", "xl/workbook.xml"}
            if not required.issubset(names):
                raise DatasetStorageError("File is not a valid XLSX workbook.")

            total_uncompressed = sum(item.file_size for item in archive.infolist())
            if total_uncompressed > MAX_XLSX_UNCOMPRESSED_BYTES:
                raise DatasetStorageError("XLSX contents exceed the allowed expanded size.")
    except (zipfile.BadZipFile, OSError) as exc:
        raise DatasetStorageError("File is not a valid XLSX workbook.") from exc


def store_uploaded_dataset(
    filename: str,
    source: BinaryIO,
    storage_dir: str | Path,
    *,
    max_size_bytes: int = MAX_FILE_SIZE_BYTES,
) -> StoredDataset:
    """Stream an upload to a UUID-named file and atomically publish it.

    The caller owns the source stream. The original filename is retained only as
    metadata; it is never joined to the storage directory or used for a disk path.
    """
    if not hasattr(source, "read"):
        raise TypeError("source must be a binary file-like object.")

    extension = PurePath(filename).suffix.lower() if filename else ""
    if extension not in {".csv", ".xlsx"}:
        validate_upload_metadata(filename, 0)

    root = Path(storage_dir)
    root.mkdir(parents=True, exist_ok=True)

    dataset_id = uuid.uuid4().hex
    final_path = root / f"{dataset_id}{extension}"
    temporary_path: Path | None = None
    digest = hashlib.sha256()
    size_bytes = 0

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            prefix=".upload-",
            suffix=".tmp",
            dir=root,
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            while True:
                chunk = source.read(CHUNK_SIZE)
                if not chunk:
                    break
                if not isinstance(chunk, bytes):
                    raise DatasetStorageError("Upload stream must provide bytes.")

                size_bytes += len(chunk)
                if size_bytes > max_size_bytes:
                    raise DatasetStorageError(
                        f"File exceeds the maximum allowed size of "
                        f"{max_size_bytes} bytes."
                    )

                digest.update(chunk)
                temporary.write(chunk)

            temporary.flush()
            os.fsync(temporary.fileno())

        validate_upload_metadata(filename, size_bytes)
        _validate_file_content(temporary_path, extension)
        os.replace(temporary_path, final_path)
        temporary_path = None

        return StoredDataset(
            dataset_id=dataset_id,
            original_filename=filename,
            stored_path=final_path,
            size_bytes=size_bytes,
            sha256=digest.hexdigest(),
            extension=extension,
        )
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

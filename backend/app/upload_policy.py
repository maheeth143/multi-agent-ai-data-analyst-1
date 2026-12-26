
from pathlib import PurePath

ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024

def validate_upload_metadata(filename: str, size_bytes: int) -> None:
    """Validate the uploaded file's name and size."""

    if not filename or not filename.strip():
        raise ValueError("Filename is required.")

    extension = PurePath(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only CSV and XLSX files are supported.")

    if size_bytes < 0:
        raise ValueError("File size cannot be negative.")

    if size_bytes > MAX_FILE_SIZE_BYTES:
        raise ValueError("File exceeds the maximum allowed size of 25 MB.")

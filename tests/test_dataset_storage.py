import io
import zipfile

import pytest

from backend.app.dataset_storage import (
    DatasetStorageError,
    store_uploaded_dataset,
)


def _xlsx_bytes() -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr("xl/workbook.xml", "<workbook/>")
    return stream.getvalue()


def test_stores_csv_with_generated_name_and_metadata(tmp_path):
    content = b"name,amount\nA,10\n"
    result = store_uploaded_dataset(
        "sales.csv",
        io.BytesIO(content),
        tmp_path,
    )

    assert result.stored_path.parent == tmp_path
    assert result.stored_path.name == f"{result.dataset_id}.csv"
    assert result.stored_path.read_bytes() == content
    assert result.size_bytes == len(content)
    assert result.sha256
    assert result.to_dict()["original_filename"] == "sales.csv"


def test_stores_valid_xlsx(tmp_path):
    content = _xlsx_bytes()
    result = store_uploaded_dataset("report.xlsx", io.BytesIO(content), tmp_path)

    assert result.stored_path.suffix == ".xlsx"
    assert result.stored_path.read_bytes() == content


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("notes.txt", b"hello"),
        ("empty.csv", b""),
        ("invalid.csv", b"\xff\xfe"),
        ("broken.xlsx", b"not a zip archive"),
        ("wrong.xlsx", b"name,value\nA,1\n"),
    ],
)
def test_rejects_invalid_uploads_without_leaving_files(tmp_path, filename, content):
    with pytest.raises(ValueError):
        store_uploaded_dataset(filename, io.BytesIO(content), tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_rejects_upload_over_limit_and_cleans_temporary_file(tmp_path):
    with pytest.raises(DatasetStorageError, match="maximum allowed size"):
        store_uploaded_dataset(
            "large.csv",
            io.BytesIO(b"a,b\n1,2\n"),
            tmp_path,
            max_size_bytes=3,
        )

    assert list(tmp_path.iterdir()) == []


def test_filename_is_never_used_as_storage_path(tmp_path):
    result = store_uploaded_dataset(
        "../../outside.csv",
        io.BytesIO(b"a,b\n1,2\n"),
        tmp_path,
    )

    assert result.stored_path.parent == tmp_path
    assert result.stored_path.name == f"{result.dataset_id}.csv"

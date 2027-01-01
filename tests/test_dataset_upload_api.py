from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi.testclient import TestClient

from backend.app import main

client = TestClient(main.app)

def create_xlsx_content():
    buffer = BytesIO()

    with ZipFile(buffer, "w", ZIP_DEFLATED) as workbook:
        workbook.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="xml" ContentType="application/xml"/>'
            "</Types>",
        )
        workbook.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"/>',
        )

    return buffer.getvalue()

def test_upload_xlsx_success(tmp_path, monkeypatch):
    monkeypatch.setattr(
        main,
        "DATASET_STORAGE_DIR",
        tmp_path,
    )

    response = client.post(
        "/datasets/upload",
        files={
            "file": (
                "sales.xlsx",
                create_xlsx_content(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["dataset"]["original_filename"] == "sales.xlsx"
    assert data["dataset"]["extension"] == ".xlsx"


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200


def test_upload_csv_success(tmp_path, monkeypatch):
    monkeypatch.setattr(
        main,
        "DATASET_STORAGE_DIR",
        tmp_path,
    )

    csv_content = b"name,age\nAlice,25\nBob,30\n"

    response = client.post(
        "/datasets/upload",
        files={
            "file": (
                "people.csv",
                csv_content,
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["message"] == "Dataset uploaded successfully."
    assert data["dataset"]["original_filename"] == "people.csv"
    assert data["dataset"]["extension"] == ".csv"


def test_upload_unsupported_file_type(tmp_path, monkeypatch):
    monkeypatch.setattr(
        main,
        "DATASET_STORAGE_DIR",
        tmp_path,
    )

    response = client.post(
        "/datasets/upload",
        files={
            "file": (
                "notes.txt",
                b"This is a text file.",
                "text/plain",
            )
        },
    )

    assert response.status_code == 400
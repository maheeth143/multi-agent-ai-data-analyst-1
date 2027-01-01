from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile

from backend.app.dataset_storage import store_uploaded_dataset

DATASET_STORAGE_DIR = (
    Path(__file__).resolve().parents[2] / "local-data" / "datasets"
)
app = FastAPI(
    title="Multi-Agent AI Data Analyst API",
    description="Backend API for the Multi-Agent AI Data Analyst project",
    version="0.1.0",
)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "message": "Backend API is running",
    }

@app.post("/datasets/upload")
def upload_dataset(file: UploadFile = File(...)):
    """Upload and securely store a CSV or XLSX dataset."""

    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required.",
        )

    try:
        stored_dataset = store_uploaded_dataset(
            filename=file.filename,
            source=file.file,
            storage_dir=DATASET_STORAGE_DIR,
        )

        return {
            "message": "Dataset uploaded successfully.",
            "dataset": stored_dataset.to_dict(),
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    finally:
        file.file.close()
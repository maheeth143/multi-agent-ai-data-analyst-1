
from fastapi import FastAPI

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

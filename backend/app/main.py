from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .prediction_service import PredictionService


app = FastAPI(title="GIS Construction Site Suitability API", version="1.0.0")
PROJECT_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIR = PROJECT_ROOT / "frontend"
ASSETS_DIR = FRONTEND_DIR / "assets"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

service = PredictionService()
app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/predict")
async def predict(
    image: UploadFile = File(...),
    slope: float = Form(...),
    elevation: float = Form(...),
    rainfall: float = Form(...),
    candidate_locations: str | None = Form(default=None),
) -> dict:
    image_bytes = await image.read()
    return service.predict_from_upload(
        image_bytes=image_bytes,
        original_filename=image.filename or "upload.jpg",
        slope=slope,
        elevation=elevation,
        rainfall=rainfall,
        candidate_locations_json=candidate_locations,
    )

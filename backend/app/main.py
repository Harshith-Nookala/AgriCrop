from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.db.mongo import init_indexes
from app.routers import fields, disease, moisture, reports

app = FastAPI(
    title="AgriCrop API",
    description="Geospatial Plant Disease & Soil Moisture Intelligence Network",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(fields.router)
app.include_router(disease.router)
app.include_router(moisture.router)
app.include_router(reports.router)


@app.on_event("startup")
async def startup_event():
    import os
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    await init_indexes()


@app.get("/")
async def root():
    return {"status": "AgriCrop API running"}


@app.get("/health")
async def health():
    return {"status": "ok"}

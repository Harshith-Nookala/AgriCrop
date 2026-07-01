from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
from pathlib import Path
from datetime import datetime
from bson import ObjectId
import os

from database import connect_db, close_db, get_db
from models.disease_model import disease_classifier
from models.moisture_model import moisture_predictor

app = FastAPI(title="AgriCrop API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve frontend static files
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")


@app.on_event("startup")
async def startup():
    await connect_db()
    # Auto-seed demo data
    try:
        from seed import seed
        await seed()
    except Exception as e:
        print(f"Seed skipped: {e}")


@app.on_event("shutdown")
async def shutdown():
    await close_db()


# ─── SERVE FRONTEND ─────────────────────────────────────────────────────────

@app.get("/")
async def serve_dashboard():
    index = FRONTEND_DIR / "index.html"
    if index.exists():
        return FileResponse(str(index))
    return {"message": "AgriCrop API running. Frontend not found."}


# ─── HEALTH ──────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "AgriCrop API"}


# ─── FIELDS ──────────────────────────────────────────────────────────────────

@app.get("/api/fields")
async def list_fields():
    db = get_db()
    cursor = db.fields.find({})
    fields = []
    async for doc in cursor:
        fields.append({
            "id": str(doc["_id"]),
            "name": doc["name"],
            "crop_type": doc["crop_type"],
            "area_ha": doc.get("area_ha", 0),
            "owner": doc.get("owner", ""),
            "location": doc["location"],
        })
    return fields


class FieldCreate(BaseModel):
    name: str
    crop_type: str
    area_ha: float
    owner: Optional[str] = ""
    longitude: float
    latitude: float


@app.post("/api/fields", status_code=201)
async def create_field(field: FieldCreate):
    db = get_db()
    doc = {
        "name": field.name,
        "crop_type": field.crop_type,
        "area_ha": field.area_ha,
        "owner": field.owner,
        "location": {
            "type": "Point",
            "coordinates": [field.longitude, field.latitude]
        },
        "created_at": datetime.utcnow(),
    }
    result = await db.fields.insert_one(doc)
    return {"id": str(result.inserted_id), **field.dict()}


# ─── OUTBREAKS ────────────────────────────────────────────────────────────────

@app.get("/api/outbreaks")
async def get_outbreaks(west: float, south: float, east: float, north: float):
    db = get_db()
    query = {
        "location": {
            "$geoWithin": {
                "$geometry": {
                    "type": "Polygon",
                    "coordinates": [[
                        [west, south],
                        [east, south],
                        [east, north],
                        [west, north],
                        [west, south],
                    ]]
                }
            }
        },
        "is_active": True
    }

    outbreaks = []
    async for doc in db.outbreaks.find(query).limit(100):
        outbreaks.append({
            "id": str(doc["_id"]),
            "field_name": doc.get("field_name", "Unknown"),
            "disease": doc["disease"],
            "severity": doc["severity"],
            "confidence": doc["confidence"],
            "location": doc["location"],
            "detected_at": doc.get("detected_at", datetime.utcnow()).isoformat(),
        })
    return outbreaks


# ─── TRENDS ──────────────────────────────────────────────────────────────────

@app.get("/api/trends/regional")
async def regional_trends(west: float, south: float, east: float, north: float):
    db = get_db()
    pipeline = [
        {
            "$match": {
                "location": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[
                                [west, south], [east, south],
                                [east, north], [west, north], [west, south]
                            ]]
                        }
                    }
                },
                "is_active": True
            }
        },
        {
            "$group": {
                "_id": "$disease",
                "count": {"$sum": 1},
                "avg_confidence": {"$avg": "$confidence"},
            }
        },
        {"$sort": {"count": -1}},
    ]

    breakdown = []
    total = 0
    async for doc in db.outbreaks.aggregate(pipeline):
        breakdown.append({
            "disease": doc["_id"],
            "count": doc["count"],
            "avg_confidence": round(doc["avg_confidence"], 3),
        })
        total += doc["count"]

    return {
        "total_outbreaks": total,
        "disease_breakdown": breakdown,
    }


# ─── DISEASE ANALYSIS ────────────────────────────────────────────────────────

@app.post("/api/analyze/disease")
async def analyze_disease(
    image: UploadFile = File(...),
    field_id: Optional[str] = Form(None),
):
    contents = await image.read()
    if len(contents) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large. Max 10MB.")

    prediction = disease_classifier.predict(contents)

    # Log outbreak if disease detected
    outbreak_id = None
    if prediction["is_infected"] and field_id:
        db = get_db()
        try:
            field = await db.fields.find_one({"_id": ObjectId(field_id)})
            if field:
                result = await db.outbreaks.insert_one({
                    "field_id": ObjectId(field_id),
                    "field_name": field["name"],
                    "disease": prediction["disease"],
                    "severity": prediction["severity"],
                    "confidence": prediction["confidence"],
                    "location": field["location"],
                    "detected_at": datetime.utcnow(),
                    "is_active": True,
                })
                outbreak_id = str(result.inserted_id)
        except Exception as e:
            print(f"Could not log outbreak: {e}")

    return {
        "prediction": prediction,
        "outbreak_id": outbreak_id,
    }


# ─── MOISTURE ANALYSIS ───────────────────────────────────────────────────────

class MoistureInput(BaseModel):
    temperature_c: float
    humidity_pct: float
    wind_speed_ms: float
    solar_radiation_wm2: float
    soil_depth_cm: float
    days_since_rain: float


@app.post("/api/analyze/moisture")
async def analyze_moisture(data: MoistureInput):
    prediction = moisture_predictor.predict(
        temperature_c=data.temperature_c,
        humidity_pct=data.humidity_pct,
        wind_speed_ms=data.wind_speed_ms,
        solar_radiation_wm2=data.solar_radiation_wm2,
        soil_depth_cm=data.soil_depth_cm,
        days_since_rain=data.days_since_rain,
    )
    return {"prediction": prediction}
from datetime import datetime, timezone
from collections import defaultdict

from fastapi import APIRouter, Query
from bson import ObjectId

from app.db.mongo import reports_collection
from app.models.schemas import ReportOut, GeoPoint

router = APIRouter(prefix="/reports", tags=["reports"])


def _serialize_report(doc) -> ReportOut:
    return ReportOut(
        id=str(doc["_id"]),
        field_id=doc.get("field_id", ""),
        location=GeoPoint(**doc["location"]),
        disease_label=doc.get("disease_label"),
        disease_confidence=doc.get("disease_confidence"),
        predicted_moisture_pct=doc.get("predicted_moisture_pct"),
        evaporation_rate_pct_per_day=doc.get("evaporation_rate_pct_per_day"),
        image_path=doc.get("image_path"),
        notes=doc.get("notes"),
        created_at=doc["created_at"],
    )


@router.get("/", response_model=list[ReportOut])
async def list_recent_reports(limit: int = 100):
    cursor = reports_collection.find().sort("created_at", -1).limit(limit)
    return [_serialize_report(doc) async for doc in cursor]


@router.get("/region", response_model=list[ReportOut])
async def reports_in_region(
    min_lon: float = Query(...),
    min_lat: float = Query(...),
    max_lon: float = Query(...),
    max_lat: float = Query(...),
):
    """
    Returns all disease/moisture reports inside a geographic bounding box,
    using $geoWithin on the 2dsphere index. Feeds the Leaflet.js outbreak
    map for the dashboard.
    """
    cursor = reports_collection.find({
        "location": {
            "$geoWithin": {
                "$box": [[min_lon, min_lat], [max_lon, max_lat]]
            }
        }
    })
    return [_serialize_report(doc) async for doc in cursor]


@router.get("/outbreak-zones")
async def outbreak_zones(min_confidence: float = 0.5):
    """
    Aggregates disease reports above a confidence threshold by disease label,
    returning GeoJSON-ready points for rendering active outbreak markers on
    the Leaflet.js map (color-coded by disease type / severity on the
    frontend).
    """
    cursor = reports_collection.find({
        "disease_label": {"$ne": None, "$ne": "Healthy"},
        "disease_confidence": {"$gte": min_confidence},
    })

    zones = defaultdict(lambda: {"count": 0, "points": []})
    async for doc in cursor:
        label = doc["disease_label"]
        zones[label]["count"] += 1
        zones[label]["points"].append({
            "coordinates": doc["location"]["coordinates"],
            "confidence": doc.get("disease_confidence"),
            "created_at": doc["created_at"].isoformat(),
        })

    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"disease": label, "report_count": data["count"]},
                "geometry": {
                    "type": "MultiPoint",
                    "coordinates": [p["coordinates"] for p in data["points"]],
                },
            }
            for label, data in zones.items()
        ],
    }

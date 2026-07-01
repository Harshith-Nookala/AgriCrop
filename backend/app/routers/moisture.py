from datetime import datetime, timezone

from fastapi import APIRouter

from app.db.mongo import reports_collection, fields_collection
from app.ml.moisture_model import predict_moisture
from app.models.schemas import MoistureInput, MoisturePrediction
from bson import ObjectId

router = APIRouter(prefix="/moisture", tags=["moisture"])


@router.post("/predict", response_model=MoisturePrediction)
async def predict_soil_moisture(payload: MoistureInput):
    predicted, evap_rate = predict_moisture(payload)

    field = await fields_collection.find_one({"_id": ObjectId(payload.field_id)})
    location = field["location"] if field else {"type": "Point", "coordinates": [0.0, 0.0]}

    await reports_collection.insert_one({
        "field_id": payload.field_id,
        "location": location,
        "predicted_moisture_pct": predicted,
        "evaporation_rate_pct_per_day": evap_rate,
        "created_at": datetime.now(timezone.utc),
    })

    return MoisturePrediction(
        predicted_moisture_pct=round(predicted, 2),
        evaporation_rate_pct_per_day=round(evap_rate, 3),
    )

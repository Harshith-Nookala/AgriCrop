from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
from bson import ObjectId

from app.db.mongo import fields_collection
from app.models.schemas import FieldCreate, FieldOut, GeoPoint

router = APIRouter(prefix="/fields", tags=["fields"])


def _serialize_field(doc) -> FieldOut:
    return FieldOut(
        id=str(doc["_id"]),
        owner_id=doc["owner_id"],
        name=doc["name"],
        crop_type=doc["crop_type"],
        location=GeoPoint(**doc["location"]),
        area_hectares=doc.get("area_hectares"),
        created_at=doc["created_at"],
    )


@router.post("/", response_model=FieldOut)
async def create_field(payload: FieldCreate):
    doc = {
        "owner_id": payload.owner_id,
        "name": payload.name,
        "crop_type": payload.crop_type,
        "location": {
            "type": "Point",
            "coordinates": [payload.longitude, payload.latitude],
        },
        "area_hectares": payload.area_hectares,
        "created_at": datetime.now(timezone.utc),
    }
    result = await fields_collection.insert_one(doc)
    doc["_id"] = result.inserted_id
    return _serialize_field(doc)


@router.get("/{field_id}", response_model=FieldOut)
async def get_field(field_id: str):
    doc = await fields_collection.find_one({"_id": ObjectId(field_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Field not found")
    return _serialize_field(doc)


@router.get("/owner/{owner_id}", response_model=list[FieldOut])
async def list_fields_for_owner(owner_id: str):
    cursor = fields_collection.find({"owner_id": owner_id})
    return [_serialize_field(doc) async for doc in cursor]


@router.get("/near/{longitude}/{latitude}", response_model=list[FieldOut])
async def fields_near(longitude: float, latitude: float, max_distance_m: int = 5000):
    cursor = fields_collection.find({
        "location": {
            "$near": {
                "$geometry": {"type": "Point", "coordinates": [longitude, latitude]},
                "$maxDistance": max_distance_m,
            }
        }
    })
    return [_serialize_field(doc) async for doc in cursor]

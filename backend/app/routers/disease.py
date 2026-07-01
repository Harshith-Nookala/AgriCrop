import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from PIL import Image
import io

from app.config import settings
from app.db.mongo import reports_collection
from app.ml.disease_model import predict_disease
from app.models.schemas import DiseasePrediction

router = APIRouter(prefix="/disease", tags=["disease"])


@router.post("/predict", response_model=DiseasePrediction)
async def predict_leaf_disease(
    image: UploadFile = File(...),
    field_id: str = Form(...),
    longitude: float = Form(...),
    latitude: float = Form(...),
):
    if image.content_type not in ("image/jpeg", "image/png", "image/jpg"):
        raise HTTPException(status_code=400, detail="Image must be JPEG or PNG")

    raw = await image.read()
    try:
        pil_image = Image.open(io.BytesIO(raw))
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read image file")

    label, confidence = predict_disease(pil_image)

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4().hex}_{image.filename}"
    filepath = os.path.join(settings.UPLOAD_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(raw)

    await reports_collection.insert_one({
        "field_id": field_id,
        "location": {"type": "Point", "coordinates": [longitude, latitude]},
        "disease_label": label,
        "disease_confidence": confidence,
        "image_path": filepath,
        "created_at": datetime.now(timezone.utc),
    })

    return DiseasePrediction(label=label, confidence=confidence)

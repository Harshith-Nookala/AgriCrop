from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class GeoPoint(BaseModel):
    type: str = "Point"
    coordinates: List[float]  # [longitude, latitude]


class FieldCreate(BaseModel):
    owner_id: str
    name: str
    crop_type: str
    longitude: float
    latitude: float
    area_hectares: Optional[float] = None


class FieldOut(BaseModel):
    id: str
    owner_id: str
    name: str
    crop_type: str
    location: GeoPoint
    area_hectares: Optional[float] = None
    created_at: datetime


class DiseasePrediction(BaseModel):
    label: str
    confidence: float


class MoistureInput(BaseModel):
    field_id: str
    temperature_c: float
    humidity_pct: float
    wind_speed_kmh: float
    solar_radiation: float
    soil_type_index: float
    past_moisture_readings: List[float] = Field(
        ..., description="Sequence of last N soil moisture readings (%) for the regression model"
    )


class MoisturePrediction(BaseModel):
    predicted_moisture_pct: float
    evaporation_rate_pct_per_day: float


class ReportCreate(BaseModel):
    field_id: str
    longitude: float
    latitude: float
    notes: Optional[str] = None


class ReportOut(BaseModel):
    id: str
    field_id: str
    location: GeoPoint
    disease_label: Optional[str] = None
    disease_confidence: Optional[float] = None
    predicted_moisture_pct: Optional[float] = None
    evaporation_rate_pct_per_day: Optional[float] = None
    image_path: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime


class RegionQuery(BaseModel):
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float

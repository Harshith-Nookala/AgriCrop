# AgriCrop: Geospatial Plant Disease & Soil Moisture Intelligence Network

AgriCrop helps smallholder farms detect crop fungal infections early and monitor soil moisture evaporation across geographic regions. The system combines computer vision, regression modeling, and MongoDB geospatial indexing behind a Leaflet-powered dashboard.

## Architecture

| Layer | Technology | Purpose |
| --- | --- | --- |
| AI | MobileNetV2 + Keras Sequential | Leaf disease classification and soil moisture evaporation prediction |
| Backend | FastAPI + Motor | REST API, image upload handling, geospatial queries |
| Database | MongoDB 2dsphere | Field coordinates, outbreak records, regional trend aggregation |
| Frontend | Semantic HTML + Leaflet.js | Interactive outbreak map with dynamic CSS severity markers |

## Quick Start

### 1. Start MongoDB

```bash
docker compose up -d
```

### 2. Install backend dependencies

Requires **Python 3.11–3.13**. First run downloads MobileNet ImageNet weights and trains the moisture regressor (~1–3 minutes).

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install --default-timeout=1000 -r requirements.txt
```

### 3. Run the API and dashboard

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) for the dashboard and API docs at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

On first startup, AgriCrop seeds demo fields and outbreak data near Nairobi, Kenya.

## API Endpoints

- `GET /api/health` — service status
- `GET /api/fields` — list monitored farm fields
- `POST /api/fields` — register a field with coordinates
- `GET /api/outbreaks?west&south&east&north` — outbreaks within map bounds
- `GET /api/trends/regional?west&south&east&north` — regional disease breakdown
- `POST /api/analyze/disease` — upload a leaf image for MobileNet classification
- `POST /api/analyze/moisture` — predict evaporation from environmental inputs

## Geospatial Indexing

MongoDB `2dsphere` indexes are created on startup for:

- `fields.location`
- `outbreaks.location`

Regional queries use `$geoWithin` against GeoJSON polygons derived from the map viewport.

## Project Structure

```
backend/
  main.py                 FastAPI application
  database.py             MongoDB connection + indexes
  models/
    disease_model.py      MobileNetV2 classifier
    moisture_model.py     Sequential regression model
  seed.py                 Demo farm and outbreak data
frontend/
  index.html              Semantic dashboard layout
  css/styles.css          Dynamic outbreak marker styles
  js/dashboard.js         Leaflet map + API integration
```

## Notes

- Disease model weights are generated on first run if not present. For production, replace with weights trained on labeled crop disease datasets.
- Moisture model is trained on synthetic environmental data at startup and saved to `backend/models/weights/`.

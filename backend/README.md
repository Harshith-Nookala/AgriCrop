# AgriCrop Backend

Geospatial Plant Disease & Soil Moisture Intelligence Network — Python/FastAPI backend.

## Architecture

- **AI layer**: MobileNetV2 transfer-learning classifier for leaf disease ID (`app/ml/disease_model.py`) + an LSTM-based sequential regression model for soil moisture/evaporation prediction (`app/ml/moisture_model.py`).
- **Backend & DB**: FastAPI + MongoDB (via Motor, async driver), with `2dsphere` geospatial indexes on `fields` and `reports` collections so regional crop-illness trends can be queried by geographic bounds (`$near`, `$geoWithin`).
- **API surface**: REST endpoints for fields, disease prediction (image upload), moisture prediction, and report/outbreak-zone GeoJSON — built to feed a Leaflet.js dashboard.

```
agricrop_backend/
├── app/
│   ├── main.py              # FastAPI app entrypoint
│   ├── config.py            # env settings
│   ├── db/mongo.py          # Mongo connection + 2dsphere indexes
│   ├── models/schemas.py    # Pydantic request/response models
│   ├── ml/
│   │   ├── disease_model.py # MobileNetV2 classifier
│   │   └── moisture_model.py# LSTM regression model
│   └── routers/
│       ├── fields.py
│       ├── disease.py
│       ├── moisture.py
│       └── reports.py
├── train_models.py          # training scripts for both models
├── requirements.txt
└── .env.example
```

## 1. Prerequisites

- Python 3.10 or 3.11 (TensorFlow 2.16 does not support 3.12 yet)
- MongoDB 6+ (local install or a free MongoDB Atlas cluster)
- Git (optional)

## 2. Install Python

**macOS**
```bash
brew install python@3.11
```

**Ubuntu/Debian**
```bash
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip
```

**Windows**
Download Python 3.11 from python.org and run the installer (check "Add to PATH").

## 3. Install MongoDB

**Option A — Local install (Ubuntu)**
```bash
curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc | sudo gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg --dearmor
echo "deb [signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg] http://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list
sudo apt update
sudo apt install -y mongodb-org
sudo systemctl start mongod
sudo systemctl enable mongod
```

**Option A — macOS**
```bash
brew tap mongodb/brew
brew install mongodb-community@7.0
brew services start mongodb-community@7.0
```

**Option B — MongoDB Atlas (no local install)**
Create a free cluster at https://www.mongodb.com/cloud/atlas, get the connection string, and put it in `.env` as `MONGO_URI`.

## 4. Set up the project

```bash
cd agricrop_backend

# create and activate a virtual environment
python3.11 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# install all backend dependencies
pip install --upgrade pip
pip install -r requirements.txt

# copy env file and edit values (Mongo URI, etc.)
cp .env.example .env
```

## 5. Run the API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Visit `http://localhost:8000/docs` for the interactive Swagger UI.

## 6. Train the ML models (optional — fallback heuristics run if skipped)

The API works out of the box without trained weights (it uses safe fallbacks), but for real predictions:

```bash
# Disease classifier — expects a folder of subfolders per class, e.g.
# data/leaves/Healthy/*.jpg, data/leaves/Early_Blight/*.jpg ...
python train_models.py disease --data_dir data/leaves --epochs 10

# Moisture regression — expects a CSV with columns:
# field_id,timestamp,temperature_c,humidity_pct,wind_speed_kmh,solar_radiation,soil_type_index,moisture_pct
python train_models.py moisture --data_csv data/soil_readings.csv --epochs 30
```

Trained models are saved to the paths set in `.env` (`DISEASE_MODEL_PATH`, `MOISTURE_MODEL_PATH`) and loaded automatically on next API startup.

## 7. Key endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/fields/` | Register a field with its coordinates |
| GET | `/fields/near/{lon}/{lat}` | Fields near a point |
| POST | `/disease/predict` | Upload a leaf image → disease label + confidence, stored as a geo report |
| POST | `/moisture/predict` | Predict soil moisture % / evaporation rate from weather + history |
| GET | `/reports/region?min_lon=&min_lat=&max_lon=&max_lat=` | Reports inside a bounding box (for the map) |
| GET | `/reports/outbreak-zones` | GeoJSON FeatureCollection of active outbreak clusters, for Leaflet.js |

## 8. Connecting the Leaflet.js frontend

Point your dashboard's fetch calls at `http://localhost:8000`, enable CORS origins for your frontend dev server in `.env` (`ALLOWED_ORIGINS`), and render `/reports/outbreak-zones` GeoJSON directly with `L.geoJSON(...)`, styling markers by the `disease` property.

import numpy as np
import joblib
import os
from pathlib import Path

try:
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("⚠️  scikit-learn not available, using formula-based moisture model")

WEIGHTS_DIR = Path(__file__).parent / "weights"
WEIGHTS_DIR.mkdir(exist_ok=True)
MODEL_PATH = WEIGHTS_DIR / "moisture_model.pkl"


def _generate_training_data(n=500):
    np.random.seed(42)
    temperature = np.random.uniform(15, 45, n)
    humidity = np.random.uniform(20, 95, n)
    wind_speed = np.random.uniform(0, 15, n)
    solar_radiation = np.random.uniform(100, 1000, n)
    soil_depth = np.random.uniform(5, 50, n)
    days_since_rain = np.random.uniform(0, 30, n)

    # Physics-based evaporation formula
    evaporation = (
        0.03 * temperature
        - 0.008 * humidity
        + 0.12 * wind_speed
        + 0.002 * solar_radiation
        + 0.05 * days_since_rain
        - 0.01 * soil_depth
        + np.random.normal(0, 0.3, n)
    )
    evaporation = np.clip(evaporation, 0.1, 15.0)

    X = np.column_stack([
        temperature, humidity, wind_speed,
        solar_radiation, soil_depth, days_since_rain
    ])
    return X, evaporation


class MoisturePredictor:
    def __init__(self):
        self.model = None
        self._load_or_train()

    def _load_or_train(self):
        if MODEL_PATH.exists():
            print("Loading saved moisture model...")
            self.model = joblib.load(MODEL_PATH)
            print("✅ Moisture model loaded")
            return

        if not SKLEARN_AVAILABLE:
            print("Using formula-based moisture model")
            return

        print("Training moisture regression model...")
        X, y = _generate_training_data(500)

        self.model = Pipeline([
            ("scaler", StandardScaler()),
            ("regressor", GradientBoostingRegressor(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=4,
                random_state=42
            ))
        ])
        self.model.fit(X, y)
        joblib.dump(self.model, MODEL_PATH)
        print("✅ Moisture model trained and saved")

    def predict(self, temperature_c, humidity_pct, wind_speed_ms,
                solar_radiation_wm2, soil_depth_cm, days_since_rain) -> dict:

        if self.model is not None and SKLEARN_AVAILABLE:
            X = np.array([[
                temperature_c, humidity_pct, wind_speed_ms,
                solar_radiation_wm2, soil_depth_cm, days_since_rain
            ]])
            evaporation = float(self.model.predict(X)[0])
        else:
            # Simple formula fallback
            evaporation = (
                0.03 * temperature_c
                - 0.008 * humidity_pct
                + 0.12 * wind_speed_ms
                + 0.002 * solar_radiation_wm2
                + 0.05 * days_since_rain
                - 0.01 * soil_depth_cm
            )

        evaporation = round(max(0.1, evaporation), 2)

        if evaporation < 2:
            risk = "Low"
            advisory = "Soil moisture adequate. Irrigation not needed in next 3 days."
        elif evaporation < 5:
            risk = "Moderate"
            advisory = "Monitor soil moisture. Consider irrigation within 2 days."
        elif evaporation < 8:
            risk = "High"
            advisory = "Irrigate soon. Crop stress risk within 24 hours."
        else:
            risk = "Critical"
            advisory = "Immediate irrigation required. High drought stress risk."

        return {
            "evaporation_mm_day": evaporation,
            "risk_level": risk,
            "advisory": advisory,
        }


# Singleton
moisture_predictor = MoisturePredictor()
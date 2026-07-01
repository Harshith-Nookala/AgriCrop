import os
import numpy as np
from app.config import settings

SEQUENCE_LENGTH = 7  # number of past moisture readings the model expects

_model = None


def _load_model():
    global _model
    if _model is not None:
        return _model

    if not os.path.exists(settings.MOISTURE_MODEL_PATH):
        _model = "MISSING"
        return _model

    import tensorflow as tf
    _model = tf.keras.models.load_model(settings.MOISTURE_MODEL_PATH)
    return _model


def build_sequential_regression_model(n_features: int = 5, seq_len: int = SEQUENCE_LENGTH):
    """
    Builds a sequential (LSTM-based) regression model that predicts the
    next-step soil moisture % / evaporation rate from a short history of
    weather + soil readings. Train separately, then save weights to
    settings.MOISTURE_MODEL_PATH.
    """
    import tensorflow as tf
    from tensorflow.keras import layers, models

    model = models.Sequential([
        layers.Input(shape=(seq_len, n_features)),
        layers.LSTM(64, return_sequences=True),
        layers.LSTM(32),
        layers.Dense(16, activation="relu"),
        layers.Dense(1, activation="linear"),  # predicted moisture %
    ])
    model.compile(optimizer="adam", loss="mse", metrics=["mae"])
    return model


def _build_feature_sequence(payload) -> np.ndarray:
    """
    Combines static weather/soil features with the moisture history into
    a (seq_len, n_features) array. Pads/truncates history to SEQUENCE_LENGTH.
    """
    history = list(payload.past_moisture_readings)[-SEQUENCE_LENGTH:]
    while len(history) < SEQUENCE_LENGTH:
        history.insert(0, history[0] if history else 0.0)

    static_features = [
        payload.temperature_c,
        payload.humidity_pct,
        payload.wind_speed_kmh,
        payload.solar_radiation,
        payload.soil_type_index,
    ]

    seq = np.array([static_features + [h] for h in history], dtype="float32")
    return np.expand_dims(seq, axis=0)


def predict_moisture(payload):
    model = _load_model()
    x = _build_feature_sequence(payload)

    last_reading = payload.past_moisture_readings[-1] if payload.past_moisture_readings else 0.0

    if model == "MISSING":
        # Heuristic fallback (Penman-style simplified evaporation proxy)
        evap = max(
            0.0,
            0.05 * payload.temperature_c
            + 0.02 * payload.wind_speed_kmh
            + 0.01 * payload.solar_radiation
            - 0.03 * payload.humidity_pct / 10
        )
        predicted = max(0.0, last_reading - evap)
        return predicted, evap

    pred = model.predict(x, verbose=0)[0][0]
    predicted = float(pred)
    evap_rate = max(0.0, last_reading - predicted)
    return predicted, evap_rate

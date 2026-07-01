import os
import numpy as np
from PIL import Image
from app.config import settings

DISEASE_CLASSES = [
    "Healthy",
    "Early_Blight",
    "Late_Blight",
    "Leaf_Rust",
    "Powdery_Mildew",
    "Bacterial_Spot",
    "Mosaic_Virus",
]

_model = None


def _load_model():
    """
    Lazily loads the MobileNet-based disease classifier so the API
    can start even if the trained weights file isn't present yet.
    """
    global _model
    if _model is not None:
        return _model

    if not os.path.exists(settings.DISEASE_MODEL_PATH):
        _model = "MISSING"
        return _model

    import tensorflow as tf
    _model = tf.keras.models.load_model(settings.DISEASE_MODEL_PATH)
    return _model


def build_mobilenet_model(num_classes: int = len(DISEASE_CLASSES)):
    """
    Builds a transfer-learning MobileNetV2 classifier head for leaf disease
    identification. Use this in a separate training script, then save the
    model to settings.DISEASE_MODEL_PATH.
    """
    import tensorflow as tf
    from tensorflow.keras import layers, models

    base = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3), include_top=False, weights="imagenet"
    )
    base.trainable = False

    model = models.Sequential([
        base,
        layers.GlobalAveragePooling2D(),
        layers.Dense(128, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(num_classes, activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="categorical_crossentropy", metrics=["accuracy"])
    return model


def preprocess_image(image: Image.Image) -> np.ndarray:
    image = image.convert("RGB").resize((224, 224))
    arr = np.array(image).astype("float32")
    arr = arr / 127.5 - 1.0  # MobileNetV2 preprocessing range [-1, 1]
    return np.expand_dims(arr, axis=0)


def predict_disease(image: Image.Image):
    model = _load_model()
    arr = preprocess_image(image)

    if model == "MISSING":
        # Fallback so the endpoint is testable before a trained model exists
        idx = int(np.random.choice(len(DISEASE_CLASSES)))
        return DISEASE_CLASSES[idx], 0.0

    preds = model.predict(arr, verbose=0)[0]
    idx = int(np.argmax(preds))
    return DISEASE_CLASSES[idx], float(preds[idx])

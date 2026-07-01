"""
Training entry points for the two AgriCrop models.
Run these against your own labeled datasets; this script just wires up
the model architectures defined in app/ml/*.py and saves trained weights
to the paths referenced in .env.

Usage:
    python train_models.py disease --data_dir path/to/leaf_images
    python train_models.py moisture --data_csv path/to/soil_data.csv
"""
import sys
import argparse
import numpy as np

sys.path.append(".")

from app.ml.disease_model import build_mobilenet_model, DISEASE_CLASSES
from app.ml.moisture_model import build_sequential_regression_model, SEQUENCE_LENGTH
from app.config import settings


def train_disease_model(data_dir: str, epochs: int = 10):
    import tensorflow as tf

    train_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir, image_size=(224, 224), batch_size=32, label_mode="categorical",
        validation_split=0.2, subset="training", seed=42,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir, image_size=(224, 224), batch_size=32, label_mode="categorical",
        validation_split=0.2, subset="validation", seed=42,
    )

    normalization = tf.keras.layers.Rescaling(1.0 / 127.5, offset=-1)
    train_ds = train_ds.map(lambda x, y: (normalization(x), y))
    val_ds = val_ds.map(lambda x, y: (normalization(x), y))

    model = build_mobilenet_model(num_classes=len(DISEASE_CLASSES))
    model.fit(train_ds, validation_data=val_ds, epochs=epochs)
    model.save(settings.DISEASE_MODEL_PATH)
    print(f"Saved disease model to {settings.DISEASE_MODEL_PATH}")


def train_moisture_model(data_csv: str, epochs: int = 30):
    import pandas as pd

    df = pd.read_csv(data_csv)
    feature_cols = ["temperature_c", "humidity_pct", "wind_speed_kmh",
                     "solar_radiation", "soil_type_index", "moisture_pct"]

    sequences, targets = [], []
    for field_id, group in df.groupby("field_id"):
        group = group.sort_values("timestamp")
        values = group[feature_cols].values
        for i in range(len(values) - SEQUENCE_LENGTH):
            sequences.append(values[i:i + SEQUENCE_LENGTH])
            targets.append(values[i + SEQUENCE_LENGTH][-1])  # next moisture_pct

    X = np.array(sequences, dtype="float32")
    y = np.array(targets, dtype="float32")

    model = build_sequential_regression_model(n_features=len(feature_cols), seq_len=SEQUENCE_LENGTH)
    model.fit(X, y, epochs=epochs, validation_split=0.2)
    model.save(settings.MOISTURE_MODEL_PATH)
    print(f"Saved moisture model to {settings.MOISTURE_MODEL_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="task", required=True)

    p1 = sub.add_parser("disease")
    p1.add_argument("--data_dir", required=True, help="Directory of class-labeled subfolders of leaf images")
    p1.add_argument("--epochs", type=int, default=10)

    p2 = sub.add_parser("moisture")
    p2.add_argument("--data_csv", required=True, help="CSV with field_id,timestamp,weather+soil columns")
    p2.add_argument("--epochs", type=int, default=30)

    args = parser.parse_args()
    if args.task == "disease":
        train_disease_model(args.data_dir, args.epochs)
    else:
        train_moisture_model(args.data_csv, args.epochs)

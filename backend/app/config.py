import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    MONGO_URI: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB_NAME: str = os.getenv("MONGO_DB_NAME", "agricrop")
    DISEASE_MODEL_PATH: str = os.getenv("DISEASE_MODEL_PATH", "ml_models/mobilenet_disease.h5")
    MOISTURE_MODEL_PATH: str = os.getenv("MOISTURE_MODEL_PATH", "ml_models/moisture_model.h5")
    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads")
    ALLOWED_ORIGINS: list = os.getenv("ALLOWED_ORIGINS", "*").split(",")


settings = Settings()

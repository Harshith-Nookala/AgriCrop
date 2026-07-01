from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client = AsyncIOMotorClient(settings.MONGO_URI)
db = client[settings.MONGO_DB_NAME]

fields_collection = db["fields"]          # one doc per registered farm field
reports_collection = db["reports"]        # one doc per disease/moisture report (geo point)
users_collection = db["users"]


async def init_indexes():
    """
    Create 2dsphere geospatial indexes so we can run $near / $geoWithin
    queries to map regional crop illness trends by geographic bounds.
    """
    await fields_collection.create_index([("location", "2dsphere")])
    await reports_collection.create_index([("location", "2dsphere")])
    await reports_collection.create_index([("created_at", -1)])
    await reports_collection.create_index([("disease_label", 1)])

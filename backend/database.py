import os
from motor.motor_asyncio import AsyncIOMotorClient

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "agricrop")

# Create client once at module level — never close it
client = AsyncIOMotorClient(MONGODB_URL)
db = client[DATABASE_NAME]


async def connect_db():
    global db
    # Create geospatial indexes
    try:
        await db.fields.create_index([("location", "2dsphere")])
        await db.outbreaks.create_index([("location", "2dsphere")])
        print("✅ Connected to MongoDB and indexes created")
    except Exception as e:
        print(f"Index creation note: {e}")


async def close_db():
    # Don't close — keep connection alive for hot reload
    print("Shutdown event (connection kept alive)")


def get_db():
    return db
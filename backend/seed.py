import asyncio
import random
from datetime import datetime, timedelta
from database import connect_db, get_db, close_db

# Demo farm fields near Nairobi, Kenya
DEMO_FIELDS = [
    {
        "name": "Karura North Plot",
        "crop_type": "Maize",
        "area_ha": 2.4,
        "location": {"type": "Point", "coordinates": [36.8150, -1.2610]},
        "owner": "Jane Wanjiku",
    },
    {
        "name": "Ruiru Valley Farm",
        "crop_type": "Wheat",
        "area_ha": 5.1,
        "location": {"type": "Point", "coordinates": [36.9610, -1.1473]},
        "owner": "Peter Kamau",
    },
    {
        "name": "Limuru Highland",
        "crop_type": "Potato",
        "area_ha": 3.8,
        "location": {"type": "Point", "coordinates": [36.6479, -1.1102]},
        "owner": "Mary Njeri",
    },
    {
        "name": "Thika Riverside",
        "crop_type": "Tomato",
        "area_ha": 1.9,
        "location": {"type": "Point", "coordinates": [37.0827, -1.0332]},
        "owner": "Samuel Mwangi",
    },
    {
        "name": "Kikuyu Central",
        "crop_type": "Bean",
        "area_ha": 4.2,
        "location": {"type": "Point", "coordinates": [36.6606, -1.2441]},
        "owner": "Grace Wairimu",
    },
]

DISEASES = [
    ("rust", "high", 0.85),
    ("powdery_mildew", "moderate", 0.72),
    ("leaf_blight", "high", 0.91),
    ("anthracnose", "critical", 0.88),
    ("healthy", "low", 0.95),
]


async def seed():
    await connect_db()
    db = get_db()

    # Skip if already seeded
    existing = await db.fields.count_documents({})
    if existing > 0:
        print(f"Database already has {existing} fields. Skipping seed.")
        await close_db()
        return

    print("Seeding demo data...")

    # Insert fields
    field_ids = []
    for field_data in DEMO_FIELDS:
        result = await db.fields.insert_one({**field_data, "created_at": datetime.utcnow()})
        field_ids.append({"id": result.inserted_id, "name": field_data["name"]})

    print(f"✅ Inserted {len(field_ids)} fields")

    # Insert outbreak records
    outbreaks = []
    for i in range(20):
        field = random.choice(field_ids)
        disease, severity, confidence = random.choice(DISEASES)

        # Spread coordinates around field
        base_lng = 36.82 + random.uniform(-0.3, 0.3)
        base_lat = -1.28 + random.uniform(-0.2, 0.2)

        outbreaks.append({
            "field_id": field["id"],
            "field_name": field["name"],
            "disease": disease,
            "severity": severity,
            "confidence": confidence,
            "location": {"type": "Point", "coordinates": [base_lng, base_lat]},
            "detected_at": datetime.utcnow() - timedelta(days=random.randint(0, 14)),
            "is_active": random.random() > 0.2,
        })

    await db.outbreaks.insert_many(outbreaks)
    print(f"✅ Inserted {len(outbreaks)} outbreak records")

    await close_db()
    print("Seeding complete!")


if __name__ == "__main__":
    asyncio.run(seed())
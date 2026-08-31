import os
import logging
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError

logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "parakh_voice_db")

class DatabaseState:
    client: AsyncIOMotorClient = None
    db = None
    is_degraded: bool = True

db_state = DatabaseState()

async def init_indexes():
    if db_state.is_degraded or db_state.db is None:
        return
    try:
        # speakers: { "speaker_id": 1 } (Unique), { "organization_id": 1 }
        await db_state.db.speakers.create_index("speaker_id", unique=True)
        await db_state.db.speakers.create_index("organization_id")

        # speaker_profiles: { "speaker_id": 1 } (Unique), { "profile_id": 1 } (Unique)
        await db_state.db.speaker_profiles.create_index("speaker_id", unique=True)
        await db_state.db.speaker_profiles.create_index("profile_id", unique=True)

        # sessions: { "session_id": 1 } (Unique), { "status": 1 }, { "started_at": -1 }
        await db_state.db.sessions.create_index("session_id", unique=True)
        await db_state.db.sessions.create_index("status")
        await db_state.db.sessions.create_index([("started_at", -1)])

        # voice_analysis: { "session_id": 1, "window_index": 1 }, { "created_at": -1 }
        # TTL Index: { "created_at": 1 }, expireAfterSeconds: 604800
        await db_state.db.voice_analysis.create_index([("session_id", 1), ("window_index", 1)])
        await db_state.db.voice_analysis.create_index([("created_at", -1)])
        await db_state.db.voice_analysis.create_index("created_at", expireAfterSeconds=604800)

        # risk_events: { "session_id": 1 }, { "risk_level": 1 }, { "timestamp": -1 }
        await db_state.db.risk_events.create_index("session_id")
        await db_state.db.risk_events.create_index("risk_level")
        await db_state.db.risk_events.create_index([("timestamp", -1)])

        # alerts: { "alert_id": 1 } (Unique), { "session_id": 1 }, { "delivered_at": -1 }
        await db_state.db.alerts.create_index("alert_id", unique=True)
        await db_state.db.alerts.create_index("session_id")
        await db_state.db.alerts.create_index([("delivered_at", -1)])

        # audit_events: { "entry_id": 1 } (Unique), { "session_id": 1 }, { "hash": 1 }
        await db_state.db.audit_events.create_index("entry_id", unique=True)
        await db_state.db.audit_events.create_index("session_id")
        await db_state.db.audit_events.create_index("hash")

        # policies: { "policy_name": 1 } (Unique)
        await db_state.db.policies.create_index("policy_name", unique=True)
        
        logger.info("MongoDB indexes initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize MongoDB indexes: {e}")

async def connect_to_mongo():
    logger.info("Connecting to MongoDB...")
    try:
        db_state.client = AsyncIOMotorClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
        # Verify connection
        await db_state.client.admin.command('ping')
        db_state.db = db_state.client[MONGODB_DATABASE]
        db_state.is_degraded = False
        logger.info("Connected to MongoDB successfully.")
        await init_indexes()
    except (ConnectionFailure, ServerSelectionTimeoutError) as e:
        logger.warning(f"MongoDB connection failed: {e}. Running in degraded mode. Analytics and persistent states will not be saved.")
        db_state.is_degraded = True
    except Exception as e:
        logger.error(f"Unexpected error connecting to MongoDB: {e}")
        db_state.is_degraded = True

async def close_mongo_connection():
    if db_state.client:
        logger.info("Closing MongoDB connection...")
        db_state.client.close()
        logger.info("MongoDB connection closed.")

def get_db():
    if db_state.is_degraded:
        return None
    return db_state.db

"""MongoDB: transcripts, extracted JSON and decision logs.

Losing one of these must never break a call. If MongoDB is down the document
waits in the PostgreSQL table mongo_outbox and flush() sends it later.
Every document has a fixed _id, so sending it twice changes nothing.
"""

import json
import logging
from datetime import datetime, timezone
from functools import lru_cache

from bson import json_util
from pymongo import MongoClient
from pymongo.errors import PyMongoError

from app import config, db

logger = logging.getLogger("repair-voice-agent")


@lru_cache(maxsize=1)
def client() -> MongoClient:
    return MongoClient(config.MONGO_URL, serverSelectionTimeoutMS=2000, connectTimeoutMS=2000, socketTimeoutMS=5000)


def mongo():
    return client()[config.MONGO_DB]


def reset() -> None:
    for name in ("transcripts", "extractions", "decisions"):
        mongo()[name].drop()
    mongo().decisions.create_index([("needs_human", 1), ("resolved", 1), ("at", 1)])


def save(collection: str, doc: dict) -> None:
    try:
        mongo()[collection].replace_one({"_id": doc["_id"]}, doc, upsert=True)
    except PyMongoError as error:
        logger.warning("MongoDB is unavailable (%s). Keeping the document in PostgreSQL.", type(error).__name__)
        try:
            db.query("INSERT INTO mongo_outbox (collection, doc) VALUES (%s, %s)", (collection, json_util.dumps(doc)))
        except Exception:
            logger.error("Both databases are unavailable. Unsaved document: %s", json_util.dumps(doc))


def flush() -> int:
    """Send documents that waited while MongoDB was down, oldest first."""
    rows = db.query("SELECT id, collection, doc FROM mongo_outbox ORDER BY id")
    for row in rows:
        doc = json_util.loads(json.dumps(row["doc"]))
        mongo()[row["collection"]].replace_one({"_id": doc["_id"]}, doc, upsert=True)
        db.query("DELETE FROM mongo_outbox WHERE id = %s", (row["id"],))
    return len(rows)


def decision(key: str, agent: str, choice: str, reason: str, needs_human: bool = False,
             priority: int = 0, **extra) -> None:
    """One decision with its one-line reason. priority 1 = urgent."""
    save("decisions", {
        "_id": key, "agent": agent, "decision": choice, "reason": reason, "needs_human": needs_human,
        "priority": priority, "resolved": False, "model": config.MODEL, "at": datetime.now(timezone.utc), **extra,
    })


def human_cases() -> list[dict]:
    return list(mongo().decisions.find({"needs_human": True, "resolved": False}).sort([("priority", -1), ("at", 1)]))

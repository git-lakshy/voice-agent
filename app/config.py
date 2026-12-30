"""Settings from .env, and the limits the agents work within."""

import os
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
TIME_ZONE = "Asia/Kolkata"

MODEL = os.getenv("MODEL") or "offline"
MODEL_RPM = int(os.getenv("MODEL_RPM") or 10)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL") or ""
DATABASE_URL = os.getenv("DATABASE_URL") or "postgresql://agent:agent@localhost:5433/repair"
MONGO_URL = os.getenv("MONGO_URL") or "mongodb://localhost:27018"
MONGO_DB = os.getenv("MONGO_DB") or "repair"

MAX_NO_ANSWER = 2    # calls that ring out before a person takes over
MAX_MISTAKES = 3     # wrong keys or unclear replies at the menu
MAX_ASKS = 3         # times the detail agent asks for missing details
MAX_TIME_MISSES = 2  # vague or full times before a person takes over
MAX_TURNS = 12       # customer turns in one call, whatever happens


def tomorrow() -> date:
    return datetime.now(ZoneInfo(TIME_ZONE)).date() + timedelta(days=1)

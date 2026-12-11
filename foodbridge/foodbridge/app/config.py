"""Settings you may want to change. Environment variables override defaults."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    DATABASE = os.environ.get("FOODBRIDGE_DB", str(BASE_DIR / "foodbridge.db"))
    # Food must be collected within this many hours of being posted.
    MAX_PICKUP_HOURS = 48

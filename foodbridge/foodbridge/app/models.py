"""Data model shared by every layer."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

STATUS_AVAILABLE = "available"
STATUS_CLAIMED = "claimed"


def to_iso(moment: datetime) -> str:
    """Store every timestamp as UTC with a fixed format so strings sort correctly."""
    return moment.astimezone(timezone.utc).replace(microsecond=0).isoformat()


def from_iso(text: str) -> datetime:
    return datetime.fromisoformat(text)


@dataclass(frozen=True)
class Offer:
    """A portion of surplus food somebody is giving away."""

    title: str
    description: str
    servings: int
    area: str
    contact: str
    pickup_by: datetime
    created_at: datetime
    status: str = STATUS_AVAILABLE
    claimed_by: str | None = None
    id: int | None = None

    def to_public_dict(self) -> dict:
        """What anyone may see. The contact is deliberately left out until claimed."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "servings": self.servings,
            "area": self.area,
            "pickup_by": to_iso(self.pickup_by),
            "created_at": to_iso(self.created_at),
            "status": self.status,
        }

"""Business rules: validation and the claim workflow. No SQL and no HTTP here."""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from typing import Callable

from app.database import OfferRepository
from app.models import STATUS_AVAILABLE, STATUS_CLAIMED, Offer

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[\d\s+\-()]{7,20}$")
MAX_SERVINGS = 500
MAX_DESCRIPTION = 300


class ValidationError(ValueError):
    """The user sent something we cannot accept."""


class NotFoundError(LookupError):
    """The requested offer does not exist."""


class ConflictError(RuntimeError):
    """The action is no longer possible (already claimed or expired)."""


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class OfferService:
    def __init__(
        self,
        repository: OfferRepository,
        clock: Callable[[], datetime] = _utc_now,
        max_pickup_hours: int = 48,
    ) -> None:
        self._repo = repository
        self._clock = clock
        self._max_hours = max_pickup_hours

    # ------------------------------------------------------------------ create
    def create_offer(
        self,
        title: str,
        servings: object,
        area: str,
        contact: str,
        pickup_by: datetime,
        description: str = "",
    ) -> Offer:
        now = self._clock()
        description = (description or "").strip()
        if len(description) > MAX_DESCRIPTION:
            raise ValidationError(f"Description must be at most {MAX_DESCRIPTION} characters.")
        if pickup_by.tzinfo is None:
            raise ValidationError("Pickup time must include a timezone.")
        if pickup_by <= now:
            raise ValidationError("Pickup time must be in the future.")
        if pickup_by > now + timedelta(hours=self._max_hours):
            raise ValidationError(
                f"Pickup time must be within {self._max_hours} hours so the food stays safe."
            )

        offer = Offer(
            title=self._clean(title, "Title", 3, 80),
            description=description,
            servings=self._parse_servings(servings),
            area=self._clean(area, "Area", 2, 60),
            contact=self._parse_contact(contact),
            pickup_by=pickup_by.astimezone(timezone.utc).replace(microsecond=0),
            created_at=now.replace(microsecond=0),
        )
        return self._repo.add(offer)

    # -------------------------------------------------------------------- read
    def list_offers(self, area: str | None = None) -> list[Offer]:
        area = (area or "").strip() or None
        return self._repo.list_available(self._clock(), area)

    def stats(self) -> dict:
        return self._repo.stats(self._clock())

    # ------------------------------------------------------------------- claim
    def claim_offer(self, offer_id: int, claimer_name: str = "") -> Offer:
        """Reserve an offer. The returned offer includes the contact details."""
        name = (claimer_name or "").strip()[:40] or "A neighbour"
        now = self._clock()

        offer = self._repo.get(offer_id)
        if offer is None:
            raise NotFoundError("That offer no longer exists.")
        if offer.status != STATUS_AVAILABLE:
            raise ConflictError("Someone else has already claimed this food.")
        if offer.pickup_by <= now:
            raise ConflictError("The pickup window for this food has ended.")
        if not self._repo.claim(offer_id, name, now):
            raise ConflictError("Someone else has already claimed this food.")
        return replace(offer, status=STATUS_CLAIMED, claimed_by=name)

    # ----------------------------------------------------------------- helpers
    @staticmethod
    def _clean(value: str, label: str, low: int, high: int) -> str:
        text = " ".join((value or "").split())
        if len(text) < low:
            raise ValidationError(f"{label} must be at least {low} characters.")
        if len(text) > high:
            raise ValidationError(f"{label} must be at most {high} characters.")
        return text

    @staticmethod
    def _parse_servings(value: object) -> int:
        try:
            servings = int(value)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            raise ValidationError("Servings must be a whole number.") from None
        if not 1 <= servings <= MAX_SERVINGS:
            raise ValidationError(f"Servings must be between 1 and {MAX_SERVINGS}.")
        return servings

    @staticmethod
    def _parse_contact(value: str) -> str:
        contact = (value or "").strip()
        is_email = bool(EMAIL_RE.match(contact)) and len(contact) <= 80
        digits = re.sub(r"\D", "", contact)
        is_phone = bool(PHONE_RE.match(contact)) and len(digits) >= 7
        if not (is_email or is_phone):
            raise ValidationError("Enter a valid phone number or email address.")
        return contact

from datetime import datetime, timedelta, timezone

import pytest

from app.database import OfferRepository
from app.service import (
    ConflictError,
    NotFoundError,
    OfferService,
    ValidationError,
)

START = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)


class FakeClock:
    """A controllable clock so tests never depend on the real time."""

    def __init__(self):
        self.now = START

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def service(tmp_path, clock):
    return OfferService(OfferRepository(tmp_path / "test.db"), clock=clock)


def make(service, **overrides):
    data = dict(
        title="Vegetable biryani",
        servings=10,
        area="Riverside Colony",
        contact="98765 43210",
        pickup_by=START + timedelta(hours=2),
    )
    data.update(overrides)
    return service.create_offer(**data)


def test_create_and_list(service):
    offer = make(service)
    assert offer.id is not None
    assert [o.title for o in service.list_offers()] == ["Vegetable biryani"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"title": "ab"},
        {"servings": 0},
        {"servings": "many"},
        {"servings": 501},
        {"area": " "},
        {"contact": "not a contact"},
        {"contact": "12345"},
        {"description": "x" * 301},
        {"pickup_by": START - timedelta(minutes=1)},
        {"pickup_by": START + timedelta(hours=49)},
        {"pickup_by": datetime(2026, 12, 11, 15, 0)},  # no timezone
    ],
)
def test_rejects_invalid_input(service, overrides):
    with pytest.raises(ValidationError):
        make(service, **overrides)


def test_accepts_email_contact(service):
    assert make(service, contact="food@example.com").contact == "food@example.com"


def test_soonest_expiry_listed_first(service):
    make(service, title="Later", pickup_by=START + timedelta(hours=5))
    make(service, title="Sooner", pickup_by=START + timedelta(hours=1))
    assert [o.title for o in service.list_offers()] == ["Sooner", "Later"]


def test_expired_offers_are_hidden(service, clock):
    make(service)
    clock.now = START + timedelta(hours=3)
    assert service.list_offers() == []


def test_area_filter_is_case_insensitive(service):
    make(service, area="Riverside Colony")
    make(service, area="Market Street")
    assert len(service.list_offers(area="riverside")) == 1


def test_area_filter_treats_wildcards_literally(service):
    make(service)
    assert service.list_offers(area="%") == []


def test_claim_reveals_contact_and_hides_offer(service):
    offer = make(service)
    claimed = service.claim_offer(offer.id, "Asha")
    assert claimed.contact == "98765 43210"
    assert service.list_offers() == []


def test_cannot_claim_twice(service):
    offer = make(service)
    service.claim_offer(offer.id)
    with pytest.raises(ConflictError):
        service.claim_offer(offer.id)


def test_cannot_claim_expired_offer(service, clock):
    offer = make(service)
    clock.now = START + timedelta(hours=3)
    with pytest.raises(ConflictError):
        service.claim_offer(offer.id)


def test_claim_unknown_offer(service):
    with pytest.raises(NotFoundError):
        service.claim_offer(999)


def test_stats_count_open_offers_and_claimed_meals(service):
    first = make(service, servings=10)
    make(service, servings=4)
    service.claim_offer(first.id)
    assert service.stats() == {"open_offers": 1, "meals_shared": 10}

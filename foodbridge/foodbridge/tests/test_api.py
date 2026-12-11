from datetime import datetime, timedelta, timezone

import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "api.db")})
    return app.test_client()


def payload(**overrides):
    pickup = datetime.now(timezone.utc) + timedelta(hours=2)
    data = {
        "title": "Fresh bread",
        "servings": 6,
        "area": "Market Street",
        "contact": "baker@example.com",
        "pickup_by": pickup.isoformat(),
    }
    data.update(overrides)
    return data


def test_home_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"FoodBridge" in response.data


def test_create_then_list_hides_contact(client):
    assert client.post("/api/offers", json=payload()).status_code == 201
    offers = client.get("/api/offers").get_json()["offers"]
    assert len(offers) == 1
    assert "contact" not in offers[0]


def test_claim_returns_contact_once(client):
    offer_id = client.post("/api/offers", json=payload()).get_json()["id"]
    first = client.post(f"/api/offers/{offer_id}/claim", json={"name": "Ravi"})
    assert first.status_code == 200
    assert first.get_json()["contact"] == "baker@example.com"
    assert client.post(f"/api/offers/{offer_id}/claim", json={}).status_code == 409


def test_invalid_offer_returns_400_with_message(client):
    response = client.post("/api/offers", json=payload(servings=0))
    assert response.status_code == 400
    assert "Servings" in response.get_json()["error"]


def test_missing_pickup_time_returns_400(client):
    data = payload()
    del data["pickup_by"]
    assert client.post("/api/offers", json=data).status_code == 400


def test_claim_unknown_offer_returns_404(client):
    assert client.post("/api/offers/999/claim", json={}).status_code == 404


def test_stats_endpoint(client):
    client.post("/api/offers", json=payload())
    assert client.get("/api/stats").get_json() == {"open_offers": 1, "meals_shared": 0}

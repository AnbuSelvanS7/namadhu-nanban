"""HTTP layer: turns requests into service calls and results into JSON."""

from __future__ import annotations

from datetime import datetime

from flask import Blueprint, current_app, jsonify, render_template, request

from app.service import ConflictError, NotFoundError, OfferService, ValidationError

pages = Blueprint("pages", __name__)
api = Blueprint("api", __name__, url_prefix="/api")


def _service() -> OfferService:
    return current_app.extensions["offer_service"]


def _text(data: dict, key: str) -> str:
    value = data.get(key, "")
    return value if isinstance(value, str) else ""


def _parse_datetime(value: object) -> datetime:
    if not isinstance(value, str):
        raise ValidationError("Choose a pickup time.")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValidationError("Pickup time is not a valid date and time.") from None


@pages.get("/")
def index():
    return render_template("index.html")


@api.get("/offers")
def list_offers():
    offers = _service().list_offers(area=request.args.get("area"))
    return jsonify({"offers": [o.to_public_dict() for o in offers]})


@api.post("/offers")
def create_offer():
    data = request.get_json(silent=True) or {}
    offer = _service().create_offer(
        title=_text(data, "title"),
        description=_text(data, "description"),
        servings=data.get("servings"),
        area=_text(data, "area"),
        contact=_text(data, "contact"),
        pickup_by=_parse_datetime(data.get("pickup_by")),
    )
    return jsonify(offer.to_public_dict()), 201


@api.post("/offers/<int:offer_id>/claim")
def claim_offer(offer_id: int):
    data = request.get_json(silent=True) or {}
    offer = _service().claim_offer(offer_id, _text(data, "name"))
    # The contact is revealed only to the person who successfully claimed.
    return jsonify({"offer": offer.to_public_dict(), "contact": offer.contact})


@api.get("/stats")
def stats():
    return jsonify(_service().stats())


@api.errorhandler(ValidationError)
def _bad_request(error):
    return jsonify({"error": str(error)}), 400


@api.errorhandler(NotFoundError)
def _not_found(error):
    return jsonify({"error": str(error)}), 404


@api.errorhandler(ConflictError)
def _conflict(error):
    return jsonify({"error": str(error)}), 409

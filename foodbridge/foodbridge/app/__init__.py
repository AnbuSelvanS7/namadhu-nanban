"""FoodBridge: share surplus food with people nearby."""

from __future__ import annotations

from flask import Flask

from app.database import OfferRepository
from app.routes import api, pages
from app.service import OfferService


def create_app(config: dict | None = None) -> Flask:
    """Application factory: builds and wires every layer together."""
    app = Flask(__name__)
    app.config.from_object("app.config.Config")
    if config:
        app.config.update(config)

    repository = OfferRepository(app.config["DATABASE"])
    app.extensions["offer_service"] = OfferService(
        repository, max_pickup_hours=app.config["MAX_PICKUP_HOURS"]
    )

    app.register_blueprint(pages)
    app.register_blueprint(api)
    return app

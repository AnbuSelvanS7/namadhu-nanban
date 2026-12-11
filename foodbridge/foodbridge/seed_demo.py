"""Fill the database with sample offers so the page looks alive.

Usage:  python seed_demo.py
"""

from datetime import datetime, timedelta, timezone

from app import create_app

SAMPLES = [
    ("Vegetable biryani", 15, "Riverside Colony", "98765 43210", 1.2,
     "Cooked today at noon. Bring your own containers if you can."),
    ("Fresh bread loaves", 8, "Market Street", "bakery@example.com", 0.6,
     "Unsold from today's batch. Sealed and still soft."),
    ("Idli and sambar", 20, "Lakeview Apartments", "91234 56789", 3.5,
     "Left over from a community event. Packed in boxes."),
    ("Mixed fruit boxes", 10, "Station Road", "fruits@example.com", 5.0,
     "Apples and bananas, all in good condition."),
]


def main() -> None:
    app = create_app()
    service = app.extensions["offer_service"]
    now = datetime.now(timezone.utc)
    for title, servings, area, contact, hours, description in SAMPLES:
        service.create_offer(
            title=title,
            servings=servings,
            area=area,
            contact=contact,
            pickup_by=now + timedelta(hours=hours),
            description=description,
        )
    print(f"Added {len(SAMPLES)} sample offers.")


if __name__ == "__main__":
    main()

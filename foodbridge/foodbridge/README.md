# 🍲 FoodBridge

**Share surplus food with people nearby, before it goes to waste.**

Every day, homes, hostels, caterers and small restaurants throw away perfectly good food, while people a few streets away go hungry. FoodBridge is a small web app that connects the two. Someone posts food they cannot finish, and a neighbour claims it and picks it up before the time runs out.

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Flask](https://img.shields.io/badge/flask-3.x-lightgrey) ![Tests](https://img.shields.io/badge/tests-pytest-green) ![License](https://img.shields.io/badge/license-MIT-yellow)

> Add a screenshot here once you run it: save it as `docs/screenshot.png` and use `![FoodBridge](docs/screenshot.png)`.

---

## Features

- **Post food** with servings, area, a pickup deadline and contact details (no sign-up needed)
- **Live board** that shows the food expiring soonest first, with a countdown bar that turns amber and red as time runs out
- **Filter by area** to find food near you
- **Claim safely**: the giver's phone or email stays hidden until someone claims the food, and only the claimer sees it
- **Race-condition safe**: two people claiming at the same moment can never both win (atomic SQL update)
- **Food-safety rule**: pickup must be within 48 hours of posting (configurable)
- **Impact counter** showing how many meals have been shared
- **Your pickups** saved in your browser so you can find a contact again
- Validated input, a REST API and 29 automated tests

## Tech stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+, Flask |
| Database | SQLite (built into Python) |
| Frontend | HTML, CSS and vanilla JavaScript (no build step) |
| Tests | pytest, plus GitHub Actions CI |

---

## How to run it

You need **Python 3.10 or newer**. Check with `python --version` (or `python3 --version`).

### 1. Get the code

```bash
git clone https://github.com/<your-username>/foodbridge.git
cd foodbridge
```

### 2. Create a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional) Add sample data

```bash
python seed_demo.py
```

This adds four demo offers so the page is not empty. Skip it for a clean start.

### 5. Start the app

```bash
python run.py
```

Open **http://127.0.0.1:5000** in your browser. Press `Ctrl + C` in the terminal to stop.

### Run the tests

```bash
pytest
```

### Common problems

| Problem | Fix |
|---------|-----|
| `python` not found | Use `python3`, or reinstall Python and tick "Add to PATH" |
| `ModuleNotFoundError: flask` | Activate the virtual environment, then run `pip install -r requirements.txt` |
| Port 5000 already in use | Change `port=5000` in `run.py` (for example to `5001`) |
| Page shows no offers | Run `python seed_demo.py`, or post one using the form |
| Want a fresh database | Stop the app and delete `foodbridge.db` |

---

## Project structure

```
foodbridge/
├── app/
│   ├── __init__.py      # create_app(): wires every layer together
│   ├── config.py        # settings (database path, pickup limit)
│   ├── models.py        # Offer dataclass
│   ├── database.py      # repository layer: ALL SQL lives here
│   ├── service.py       # business rules: validation and the claim workflow
│   ├── routes.py        # HTTP layer: JSON API and the home page
│   ├── templates/
│   │   └── index.html   # the page
│   └── static/
│       ├── css/style.css
│       └── js/app.js
├── tests/               # service tests and API tests
├── run.py               # starts the dev server
├── seed_demo.py         # adds sample data
├── requirements.txt
└── pytest.ini
```

### How a request flows

```
Browser (app.js)  →  routes.py  →  service.py  →  database.py  →  SQLite
   fetch()           parse JSON     validate and     run SQL
                     return JSON    apply rules
```

Each layer has one job, so you can change one without breaking the others. For example, swapping SQLite for PostgreSQL only touches `database.py`.

---

## API reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/offers?area=` | Open offers, soonest expiry first. Optional area filter. |
| `POST` | `/api/offers` | Create an offer. |
| `POST` | `/api/offers/<id>/claim` | Claim an offer. Returns the contact details. |
| `GET` | `/api/stats` | `open_offers` and `meals_shared`. |

**Create an offer**
```bash
curl -X POST http://127.0.0.1:5000/api/offers \
  -H "Content-Type: application/json" \
  -d '{"title":"Veg biryani","servings":10,"area":"Riverside Colony",
       "contact":"98765 43210","pickup_by":"2030-01-01T18:00:00Z"}'
```

Errors come back as `{"error": "message"}` with status `400` (invalid input), `404` (not found) or `409` (already claimed or expired).

---

## How to change the project

This is the part to read if you want to make the project your own. Each recipe tells you which files to edit.

### 1. Change the name and text

| What | Where |
|------|-------|
| Site name | `app/templates/index.html` (the `<title>`, the `.brand` link) |
| Headline and intro | `app/templates/index.html` (inside `.hero`) |
| Safety tip in the footer | `app/templates/index.html` (inside `.foot`) |
| Status messages | `app/static/js/app.js` and `app/service.py` |

### 2. Change colours and fonts

Open `app/static/css/style.css`. Every colour and font is defined once at the top, in `:root`:

```css
:root {
  --leaf-deep: #1e5a43;   /* header and hero background */
  --leaf: #2f7d5b;        /* main buttons */
  --turmeric: #f0b429;    /* accent colour */
  --chilli: #c2412d;      /* urgent countdown */
  --font-display: "Bricolage Grotesque", ...;
}
```

Change a value and the whole site updates. To use another Google font, change the `<link>` in `index.html` and the font variables above.

### 3. Change the rules

| Rule | Where |
|------|-------|
| Maximum pickup window (default 48 h) | `MAX_PICKUP_HOURS` in `app/config.py`, and `MAX_HOURS` in `app/static/js/app.js` |
| Maximum servings (default 500) | `MAX_SERVINGS` in `app/service.py` |
| Title, area and description lengths | `app/service.py` (`create_offer`) |
| When the countdown turns amber or red | `urgency()` in `app/static/js/app.js` |
| How often the page refreshes | `REFRESH_MS` in `app/static/js/app.js` |

### 4. Add a new field (worked example: "Veg or non-veg")

Adding a field means touching every layer once. Follow the data from the bottom up:

1. **`app/database.py`**: add `diet TEXT NOT NULL DEFAULT 'veg'` to the `CREATE TABLE`, add it to the `INSERT` in `add()`, and read it in `_to_offer()`.
2. **`app/models.py`**: add `diet: str = "veg"` to `Offer` and include it in `to_public_dict()`.
3. **`app/service.py`**: add a `diet` parameter to `create_offer()` and reject anything other than `veg` or `non-veg`.
4. **`app/routes.py`**: pass `diet=_text(data, "diet")` in `create_offer()`.
5. **`app/templates/index.html`**: add a `<select name="diet">` to the form.
6. **`app/static/js/app.js`**: include `diet` in the payload, and show it in `renderOffer()`.
7. **`tests/`**: add a test for the valid and invalid values.

> **Heads up:** SQLite will not add the new column to an existing database. During development, stop the app and delete `foodbridge.db` so it is recreated. In production you would write a migration (`ALTER TABLE offers ADD COLUMN ...`).

### 5. Turn it into a different social cause

The architecture does not care what the "offer" is. To repurpose it:

| Idea | What an "offer" becomes |
|------|--------------------------|
| **Blood donors** | A donor with blood group, city and availability |
| **Book and uniform sharing** | Items for students who cannot afford them |
| **Clothes donation drive** | Clothes by size, with a pickup point |
| **Free tutoring** | A volunteer tutor with subject and timings |

Rename `Offer`, change the fields (recipe 4), and update the text (recipe 1). The service, API and tests stay almost the same.

### 6. Switch the database

Only `app/database.py` knows about SQLite. To move to PostgreSQL or MySQL, rewrite the methods in `OfferRepository` (`add`, `get`, `list_available`, `claim`, `stats`) using a driver such as `psycopg`. Nothing else changes, and the existing tests will tell you if you broke something.

### 7. Add a feature

| Feature | Where to start |
|---------|---------------|
| Let the giver cancel a post | New `delete()` in `database.py`, a rule in `service.py`, a `DELETE` route, and a "Cancel" button in `app.js` (add a secret token so only the giver can cancel) |
| Login for givers and receivers | Flask sessions or Flask-Login, and a `users` table |
| Map view | Add `latitude` and `longitude` (recipe 4) and show a Leaflet map |
| Dietary and allergen tags | Recipe 4, plus filter buttons in `app.js` |
| SMS or email alerts | A new `notifications.py` called from `service.create_offer()` |
| Rate limiting against spam | The `Flask-Limiter` package, applied in `routes.py` |

---

## Deploying it

**For a quick public demo**, any Python host works. On [Render](https://render.com) or [PythonAnywhere](https://www.pythonanywhere.com):

1. Push the project to GitHub.
2. Create a new web service from the repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn "app:create_app()"` (add `gunicorn` to `requirements.txt`)
5. Set `FOODBRIDGE_DB` to a path on a persistent disk. Free tiers often reset files, so data may disappear until you move to a hosted database.

Never run with `debug=True` in production.

---

## Design decisions (good to explain in interviews)

- **Layered architecture**: routes, service, repository. Each layer is testable on its own.
- **Atomic claiming**: `UPDATE ... WHERE status = 'available'` and a row-count check means two simultaneous claims cannot both succeed.
- **Privacy by design**: contact details are never in the public list response, only in the claim response.
- **Injectable clock**: the service takes a clock function, so tests control time instead of waiting for food to "expire".
- **Safe rendering**: the frontend builds the page with `textContent`, so a malicious title like `<script>` is shown as text and never executed (no XSS).
- **Parameterised SQL** everywhere, with `LIKE` wildcards escaped, to prevent SQL injection.
- **Application factory** (`create_app`) so tests can build an isolated app with a temporary database.

## Known limitations

- No accounts, so there is no way to prove who posted or claimed something. Anyone can post, which means spam is possible.
- It cannot verify food safety. The footer reminds users, but it is their responsibility.
- SQLite suits a demo or a small community, not heavy traffic.

## Contributing

Pull requests are welcome. Run `pytest` before you push; the same tests run automatically on GitHub.

## License

MIT. See `LICENSE`.

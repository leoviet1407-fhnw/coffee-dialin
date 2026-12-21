# PHIN Dial-in

> *PHIN Dial-in automates dialing in coffee: it logs each Phin or espresso brew, tells you the one change to make next, saves the recipe that works, and warns you before your beans run out.*

A web application branded for **PHIN Kafi** (Vietnamese coffee from Switzerland, [phinkafi.ch](https://phinkafi.ch), a team member's own brand), built around its coffees and two brew methods: the traditional **Phin filter** and the **espresso machine**.

> Web-based Applications · FHNW · HS26 · group project
> **Status:** working application: backend, SQLite database, frontend, login with user/admin permissions, 63 tests, Postman collection, Dockerfile. How the code works: [docs/EXPLAINED.md](docs/EXPLAINED.md).

---

## Submission overview

| What | Where |
| --- | --- |
| Source code | [`dialin_api/`](dialin_api) backend (FastAPI, SQLAlchemy) · [`frontend/`](frontend) HTML, CSS, JavaScript · [`tests/`](tests) · [`scripts/`](scripts) |
| Project documentation | This README: [analysis](#1-analysis), [design](#2-design), [implementation](#3-implementation), [known limitations](#known-limitations), [plan](#4-plan), [decisions](#decisions) · Code and database walkthrough: [`docs/EXPLAINED.md`](docs/EXPLAINED.md) |
| Team and contributions | [Team and responsibilities](#team-and-responsibilities) |
| Run locally | [Quick start](#quick-start) below; details in [Run it](#run-it); with Docker: [Run with Docker](#run-with-docker) |
| Security | [Security: action, policy, checks, limitations](#security) |
| Low-code / no-code exports | Figma design: [PHIN Dial-in in Figma](https://www.figma.com/design/wAwisPu8mBdwfxbjY021eN/PHIN-Dial-in?node-id=1-307&t=Pj0qBKTYDaNcfAln-1) · exports in [`docs/sketches/`](docs/sketches): sitemap, user flow and wireframes (`.svg`), all screens in one draw.io file (`.drawio`) |
| API contract and test requests | [`contracts/dialin-api.openapi.json`](contracts/dialin-api.openapi.json) (OpenAPI 3.1) · [`postman/phin-dialin.postman_collection.json`](postman/phin-dialin.postman_collection.json) · interactive docs at `/docs` while the app runs |
| Presentation recording (max. 20 min) | **[Watch the recording (FHNW SharePoint)](https://fhnw365-my.sharepoint.com/:v:/r/personal/phamlacviet_ha_students_fhnw_ch/Documents/PHIN-Dial-in-presentation%28sped-up%29.mp4?d=w62991e0a126c438ea9b89deee659c9cb&csf=1&web=1&nav=eyJyZWZlcnJhbEluZm8iOnsicmVmZXJyYWxBcHAiOiJPbmVEcml2ZUZvckJ1c2luZXNzIiwicmVmZXJyYWxBcHBQbGF0Zm9ybSI6IldlYiIsInJlZmVycmFsTW9kZSI6InZpZXciLCJyZWZlcnJhbFZpZXciOiJNeUZpbGVzTGlua0NvcHkifX0&e=f189Z2)** · Content: milestones, results, and one workflow in detail: logging a Phin brew → advice → saving the recipe |
| Deployed application | Not publicly hosted (optional for this course). The app runs locally with the [Quick start](#quick-start) or as a container with [Docker](#run-with-docker) (lecture 09A). |

### Quick start

Requires Python 3.10 or newer (developed with 3.13). No API keys, accounts or external services are needed; the database is created automatically with demo data.

macOS / Linux:

```bash
git clone https://github.com/leoviet1407-fhnw/coffee-dialin.git
cd coffee-dialin
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-test.txt
uvicorn dialin_api.main:app --reload
```

Windows (PowerShell):

```powershell
git clone https://github.com/leoviet1407-fhnw/coffee-dialin.git
cd coffee-dialin
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-test.txt
uvicorn dialin_api.main:app --reload
```

Then open <http://localhost:8000> (app) and <http://localhost:8000/docs> (API), and log in with a fictional demo account:

| Account | Email | Password | Role |
| --- | --- | --- | --- |
| Demo user (owns two demo coffees) | `demo@phin.local` | `phin-demo-2026` | user |
| Demo admin (may change the PHIN catalogue) | `admin@phin.local` | `phin-admin-2026` | admin |

Or create your own account on the login page (new accounts always get the user role). Run the tests with `pytest`.

---

## 1. Analysis

### The process we automate

Every bag of coffee and every brew method behaves differently. To get a good cup you adjust grind, dose, water and time over several attempts. This is called *dialing in*.

| Today (manual) | With PHIN Dial-in (automated) |
| --- | --- |
| Note the numbers in your head or on paper | Every brew is saved per coffee and method; dose and grind are prefilled from the last brew |
| Work out the ratio and check the time | Ratio is calculated and compared with the target for Phin (4–6 min) or espresso (25–30 s, ratio 1:2) |
| Guess what to change, often several things at once | One rule-based suggestion per brew, e.g. "sour and fast → grind finer" |
| Forget the recipe by the next bag | The balanced brew is saved as the recipe for that coffee and method |
| Notice the bag is empty when it is empty | Each brew subtracts its dose; a warning and a reorder link appear when about 3 brews are left |

### Users

| User | Situation | Need |
| --- | --- | --- |
| **Mia, home brewer** (primary) | Bought a PHIN starter set; brews Saigon Drip in the Phin filter most mornings. | Know what to change when the drip is too fast or the cup too bitter, and remember what worked. |
| **Jonas, espresso at home** (secondary) | Uses Da Lat Dawn in an espresso machine. | Get from a sour or bitter shot to a balanced one in fewer attempts. |
| **PHIN Kafi** (stakeholder) | Sells the coffees and filters. | Customers who succeed with the product and reorder on time. |

### Value

- **Fewer wasted brews:** one clear change per attempt instead of guessing.
- **Repeatable results:** the recipe that worked is saved per coffee and brew method.
- **Never run out:** the remaining stock is always visible, with a reorder link.
- **Learning:** every suggestion explains *why*, so users build intuition.

### Scope of the first version

| In scope | Out of scope |
| --- | --- |
| Coffees: add (from the PHIN range or "other"), view, edit, delete | Shop, cart, payments |
| Brews: log, list, delete, for **Phin filter** and **espresso** | Editing a brew (delete and log again instead) |
| Rule-based advice for the next brew | Machine learning or taste prediction |
| One saved recipe per coffee and method | Recipe history, public sharing |
| Simple stock: grams left per coffee, low-stock warning | Barcode scanning, multiple bags per coffee |
| JSON file storage | Moka pot, cold brew, milk recipes |
| *Later in the course:* user accounts, Docker | Native mobile apps |

### User stories

1. As Mia, I want to **add my coffee by picking it from the PHIN range** so that name, origin and bag size fill in automatically.
2. As Mia, I want to **log a Phin brew** and **immediately see what to change** next time.
3. As Jonas, I want to **log an espresso shot** and get advice suited to espresso.
4. As Mia, I want to **save the brew that tasted balanced as my recipe** so that I can repeat it tomorrow.
5. As Mia, I want to **see how much coffee is left** and be reminded to reorder before the bag runs out.

---

## 2. Design

### Workflow A: log a Phin brew and get advice

User: Mia · Goal: a balanced Phin coffee · Scope: one coffee, one brew at a time.

| Step | User action | Expected application response |
| --- | --- | --- |
| 1 | Open "Saigon Drip" and choose *Phin filter*. | Show the coffee, grams left, the saved recipe (if any), the brew log and the last advice. Dose and grind are prefilled. |
| 2 | Enter 18 g, 140 ml, 94 °C, drip time 3:10, taste *sour*; submit. | Validate the values and check that enough coffee is left. |
| 3 · success | Read the result. | Save the brew, subtract 18 g from stock, show ratio 1:7.8 and the advice: *"Sour and fast (3:10). Grind finer or press the screen a little firmer."* |
| 2a · alternative | Submit without a taste. | Show *"Taste: required"*, keep the other inputs, do not save. |
| 2b · alternative | Enter 18 g when only 6 g are left. | Refuse: *"Only 6 g left. Add a new bag first."* Nothing is saved or subtracted. |

### Workflow B: save the recipe

| Step | User action | Expected application response |
| --- | --- | --- |
| 1 | In the brew log, choose **Save as recipe** on a balanced brew. | Check that the brew belongs to this coffee and method and tasted balanced. |
| 2 · success | Read the confirmation. | The recipe card shows e.g. "18 g · 140 ml · 94 °C · 4:45 drip · grind 6". A later recipe for the same method replaces it. |
| 1a · alternative | Try to save a sour brew as the recipe. | Refuse: only a balanced brew can become the recipe. |

### Workflow C: running low

| Step | User action | Expected application response |
| --- | --- | --- |
| 1 | Log a brew that leaves 40 g (fewer than 3 brews at 18 g). | Show *"Running low: about 2 brews left"* with **Reorder on phinkafi.ch**. |
| 2 | Open a new bag and choose **New bag**. | Add the bag size to the grams left and update the roast date. |

### Screens

```
Coffees                                  Coffee detail
┌──────────────────────────────────┐     ┌────────────────────────────────────┐
│ ▓▓ PHIN  Coffees ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ │     │ ← All coffees                      │
│ YOUR COFFEES                     │     │ SAIGON DRIP · 100% Robusta         │
│ ┌──────────┐┌──────────┐┌──────┐ │     │ 142 g left · about 7 brews [New bag]│
│ │HANOI HAZE││DA LAT    ││SAIGON│ │     │ [ Phin filter ] [ Espresso ]       │
│ │Arabica   ││DAWN      ││DRIP  │ │     │ ┌ Recipe ────────────────────────┐ │
│ │210 g left││⚠ 30 g    ││142 g │ │     │ │ 18 g · 140 ml · 94 °C · 4:45   │ │
│ └──────────┘└──────────┘└──────┘ │     │ └────────────────────────────────┘ │
│ ADD A COFFEE                     │     │ ┌ Log a brew ────────────────────┐ │
│ [Saigon Drip ▾] Roast date [   ] │     │ │ Dose Water Temp Drip Grind     │ │
│ [ ADD ]                          │     │ │ Taste ○sour ○balanced ○bitter  │ │
└──────────────────────────────────┘     │ └────────────────────────────────┘ │
                                         │ ▌Next brew: grind finer            │
                                         │ Brew log (table)  [Save as recipe] │
                                         └────────────────────────────────────┘
```

Interface patterns (from the app design class): *cards* to browse coffees, *tabs* to switch brew method, a *form* to log a brew, a *table* to compare brews, *detail cards* for the recipe and stock.

### Brand: PHIN Kafi look and feel

| Token | Value | Use |
| --- | --- | --- |
| `--phin-red` | `#B43824` | Header, primary buttons |
| `--phin-cream` | `#F7F4E5` | Text on red, light backgrounds |
| `--phin-ink` | `#020912` | Body text on cream |
| `--phin-slate` | `#2C3638` | Secondary buttons, table headers |
| `--phin-peach` | `#FFDFB8` | Advice panel, recipe card, low-stock warning |
| Heading font | **Figtree** 500, uppercase page titles | Google Fonts |
| Body font | **Anonymous Pro** (monospace) | Google Fonts; suits the numbers in the log |
| Shapes | Square corners, 2px outlines, pill-shaped badges | |
| Logo | PHIN logo in the header | Own brand |

Accessibility: cream on red has a 5.39:1 contrast ratio (passes WCAG AA). Use full-opacity cream for body text. Never use colour alone for taste or warnings; always add a text label.

### Domain model

```
Product 0..1 ──prefills── * Coffee 1 ──── * Brew
                             1
                             └──── 0..2 Recipe ────▶ 1 Brew   (max. one recipe per method)
```

| Entity | Fields |
| --- | --- |
| **Product** (seed, read-only) | id (e.g. `saigon-drip`), name, origin, roast_level, bag_size_g, shop_url |
| **Coffee** | id, product_id (optional), name, origin, roast_level, roast_date, bag_size_g, grams_left · *derived:* low_stock, brews_left, days_off_roast |
| **Brew** | id, coffee_id, method (`phin` / `espresso`), dose_g, grind_setting, taste, rating, notes, created_at · *Phin:* water_ml, water_temp_c, drip_time_s · *espresso:* yield_g, shot_time_s · *derived:* ratio, advice |
| **Recipe** | coffee_id, method, brew_id |

Seed products: **Hanoi Haze** (100% Arabica), **Da Lat Dawn** (Robusta & Arabica blend), **Saigon Drip** (100% Robusta).

### Brewing rules: what a good brew looks like

These are the targets the app checks and the fixes it suggests. They are well-established barista rules of thumb and PHIN's own Phin brew guide: a starting point that taste always overrides.

#### Espresso machine

| Variable | Target | Notes |
| --- | --- | --- |
| Dose | **18 g** (double basket, 16–20 g) | Match the basket size; keep the dose fixed while dialing in. |
| Ratio (yield ÷ dose) | **1:2**, i.e. 18 g in → **36 g out** | On target between 1:1.8 and 1:2.2. Ristretto (1:1–1:1.5) and lungo (1:2.5–1:3) are out of scope for v1. |
| Extraction time | **25–30 s** | Counted from pressing the button (pump start) to stopping the shot. |
| Water temperature | 90–96 °C, usually **93 °C** | Lower (90–92 °C) for dark roasts and Robusta-heavy coffees, higher (94–96 °C) for light Arabica. Only advised, not logged in v1. |
| Pressure | about 9 bar | Set by the machine; not logged. |
| Grind | Fine, like table salt to powdered sugar | The main lever for time. |

| What you see and taste | Likely cause | One fix for the next shot |
| --- | --- | --- |
| Under 25 s and sour, thin or watery | Under-extracted: water runs through too fast | **Grind finer** |
| Over 30 s and bitter, dry or harsh | Over-extracted: water runs through too slowly | **Grind coarser** |
| 25–30 s but sour | Not enough extraction for this coffee | **Longer yield** (e.g. 36 → 40 g, towards 1:2.2) |
| 25–30 s but bitter | Too much extraction for this coffee | **Shorter yield** (e.g. 36 → 32 g, towards 1:1.8) |
| 25–30 s, about 1:2 and balanced | Dialed in | **Save as recipe** |

#### Phin filter

Based on PHIN's brew guide at [phinkafi.ch](https://phinkafi.ch).

| Variable | Target | Notes |
| --- | --- | --- |
| Dose | **15–20 g**, about 2–3 tablespoons | Level the grounds and press lightly with the filter screen. |
| Grind | Medium-coarse | Coarser than espresso, finer than French press. Too fine clogs the filter. |
| Water temperature | **90–96 °C** | Just off the boil. |
| Bloom | **20–30 ml**, wait **20–30 s** | Wets the grounds so they release gas and extract evenly. |
| Main pour | **100–120 ml** more, then cover | Total water **120–150 ml**. |
| Ratio (water ÷ coffee) | about **1:7** (on target 1:6–1:8) | e.g. 18 g with 130 ml. Stronger for serving over condensed milk. |
| Drip time | **4–6 min** | From the main pour to the last drop. |

| What you see and taste | Likely cause | One fix for the next brew |
| --- | --- | --- |
| Done in under 4 min and sour or weak | Water runs through too fast | **Grind finer** or **press the screen a little firmer** |
| Over 6 min (or it stops dripping) and bitter | Too fine or pressed too hard; the filter clogs | **Grind coarser** or **press more lightly** |
| 4–6 min but sour or weak | Not enough extraction | **Hotter water** (up to 96 °C) or **a little more coffee** |
| 4–6 min but bitter | Too much extraction | **Cooler water** (around 90 °C) or **a little less coffee** |
| 4–6 min, about 1:7 and balanced | Dialed in | **Save as recipe** |

#### Rules for both methods

1. **Change one thing at a time**, otherwise you can't tell what helped.
2. **Time decides the lever:** when the time is off, change the grind (or the Phin press) first. When the time is on target, adjust the ratio or the temperature.
3. **Taste decides the direction:** sour → extract more; bitter → extract less.
4. **Taste beats numbers:** a balanced brew can be saved even if the time or ratio is slightly off target.
5. **Fresh beans:** coffee is best about 7–30 days after roasting. The app shows the days since roasting; very fresh or old beans may need a re-dial.

### Business rules

| # | Rule | Response |
| --- | --- | --- |
| R1 | Input ranges per method. **Phin:** dose 10–25 g, water 60–200 ml, temperature 85–100 °C, drip time 1–10 min. **Espresso:** dose 5–30 g, yield 5–120 g, time 5–120 s. Taste is sour / balanced / bitter; rating 1–5 (optional). | 422 |
| R2 | The roast date cannot be in the future. | 422 |
| R3 | Targets from the brewing rules above. **Espresso:** 25–30 s, ratio 1:2 (on target 1:1.8–1:2.2). **Phin:** drip 4–6 min, ratio about 1:7 (on target 1:6–1:8). Each brew response reports `time_status` (fast / ok / slow) and `ratio_status` (low / ok / high). | (in every brew response) |
| R4 | Advice follows the fix tables above: one suggestion per brew; time chooses the lever, taste chooses the direction; balanced → save as recipe. | (in every brew response) |
| R5 | Only a **balanced** brew of the **same coffee and method** can become the recipe; a new recipe replaces the old one. | 422 |
| R6 | **Stock:** logging a brew subtracts its dose from `grams_left`. A brew needing more than is left is refused and nothing changes. | 409 |
| R7 | **Low stock:** when `grams_left` is less than 3 × the last dose, the coffee is flagged `low_stock` and PHIN coffees show their reorder link. | (in coffee response) |
| R8 | Deleting a brew returns its dose to stock. Deleting a coffee deletes its brews and recipes. | 204 |
| R9 | **Login:** every route except the PHIN range, register and login needs a valid token. | 401 |
| R10 | **Ownership:** each user sees and changes only their own coffees, brews and recipes; someone else's looks missing. | 404 |
| R11 | **Permission:** only an admin (permission `products:write`) may add or change PHIN coffees in the catalogue. | 403 |

### API operations

Base path `/api`. FastAPI will generate the OpenAPI contract; we commit it to `contracts/` and keep it in sync with a test.

| Method | Path | Purpose | Success | Failures |
| --- | --- | --- | --- | --- |
| POST | `/auth/register` | Create an account (role: user) | 201 | 409, 422 |
| POST | `/auth/token` | Log in: verify the password, get a signed JWT | 200 | 401 |
| GET | `/auth/me` | Who am I, which permissions | 200 | 401 |
| GET | `/products` | PHIN range to prefill "add coffee" (public) | 200 | |
| POST | `/products` | **Admin:** add a PHIN coffee | 201 + `Location` | 401, 403, 409, 422 |
| PUT | `/products/{id}` | **Admin:** change a PHIN coffee | 200 | 401, 403, 404, 422 |
| GET | `/coffees` | List coffees with stock | 200 | |
| POST | `/coffees` | Add a coffee | 201 + `Location` | 422 |
| GET | `/coffees/{id}` | Read a coffee | 200 | 404 |
| PUT | `/coffees/{id}` | Edit a coffee, e.g. new bag | 200 | 404, 422 |
| DELETE | `/coffees/{id}` | Delete a coffee | 204 | 404 |
| GET | `/coffees/{id}/brews?method=phin` | Brew log with advice | 200 | 404 |
| POST | `/coffees/{id}/brews` | Log a brew, get advice | 201 + `Location` | 404, 409, 422 |
| DELETE | `/brews/{id}` | Delete a brew | 204 | 404 |
| GET | `/coffees/{id}/recipes` | Saved recipes (max. one per method) | 200 | 404 |
| PUT | `/coffees/{id}/recipes/{method}` | Save a brew as the recipe | 200 | 404, 422 |

#### Example: log a Phin brew

```http
POST /api/coffees/3/brews
Content-Type: application/json

{"method": "phin", "dose_g": 18, "water_ml": 140, "water_temp_c": 94,
 "drip_time_s": 190, "grind_setting": "7", "taste": "sour"}
```

```http
HTTP/1.1 201 Created
Location: /api/brews/12

{"id": 12, "coffee_id": 3, "method": "phin", "...": "...", "ratio": 7.8,
 "grams_left": 124,
 "advice": {"action": "grind_finer", "time_status": "fast",
            "message": "Sour and fast (3:10). Grind finer or press the screen a little firmer."}}
```

| Failure example | Response |
| --- | --- |
| `"water_temp_c": 110` | `422`: `water_temp_c` must be at most 100 |
| `"dose_g": 18` with 6 g left | `409`: "Only 6 g left. Add a new bag first." |
| Coffee 999 | `404`: "Coffee 999 was not found." |

---

## 3. Implementation

Three logical **layers** in one server **tier**, following the course's Station Bar example. Full walkthrough, including the database design: **[docs/EXPLAINED.md](docs/EXPLAINED.md)**.

```
Browser (frontend/: HTML, CSS, JS, PHIN styling)  ──HTTP + JSON──▶  Uvicorn + FastAPI
                                                                    ├─ api.py       routes, status codes
                                                                    ├─ schemas.py   Pydantic input/output (R1)
                                                                    ├─ service.py   business rules R2, R5–R8
                                                                    │  └─ advice.py    brewing rules R3–R4 (pure functions)
                                                                    ├─ models.py    tables (SQLAlchemy ORM)
                                                                    └─ db.py        SQLite connection → data/dialin.db
```

| Part | Choice | Reason |
| --- | --- | --- |
| Backend | Python, FastAPI, Pydantic, Uvicorn | Used in class; validation and OpenAPI come from the schemas. |
| Database | **SQLite** via **SQLAlchemy 2 (ORM)** | Real tables, foreign keys, constraints and transactions in one file; no server; switch to PostgreSQL with one setting. |
| Frontend | Plain HTML, CSS, JavaScript, served by the same app | Matches the frontend class (9 Nov); no build step, no CORS. |
| Security | **pwdlib** password hashes, **PyJWT** signed tokens, role permissions | The JWT route of lecture 08A (A23–A26); our frontend calls a JSON API. |
| Tests | pytest + FastAPI `TestClient` (fresh SQLite file per test) | Every rule and status code has a test, including 401 / 403 / 404 for security. |
| Environment | GitHub Codespaces (`.devcontainer`), Docker (`Dockerfile`) | Course setup (lecture 09A); reproducible for the graders. |

### Database tables

```
users 1 ──< coffees >── 0..1 products
               1
               ├──< brews
               └──< recipes >── 1 brews      UNIQUE (coffee_id, method)
```

Deleting a coffee removes its brews and recipes (`ON DELETE CASCADE`); stock can never go negative (`CHECK grams_left >= 0`); every change runs in one transaction. `users` holds the email, the password **hash** and the role (`user` or `admin`).

### Run it

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-test.txt
uvicorn dialin_api.main:app --reload
```

- App: <http://localhost:8000> · interactive API docs: <http://localhost:8000/docs>
- In Codespaces: dependencies install automatically; run `uvicorn dialin_api.main:app --reload --host 0.0.0.0` and open port 8000 (keep it private).
- The database file `data/dialin.db` is created on first start with the PHIN range, the two fictional demo accounts and two demo coffees. Delete it to start fresh; set `DIALIN_DEMO_DATA=0` to start without demo data.
- Settings come from environment variables (see [`.env.example`](.env.example)): `DIALIN_JWT_SECRET` (signs the login tokens; without it a random key is used and everyone logs in again after a restart), `DATA_DIR` (folder of the database file), `DIALIN_DEMO_DATA`.
- Look inside: `sqlite3 data/dialin.db` then `.tables` / `SELECT * FROM coffees;`.

### Run with Docker

As in lecture 09A (slides A10–A14). Install Docker Desktop and start it, then from the project folder:

```bash
docker build -t phin-dialin:demo .
```

macOS / Linux:

```bash
mkdir -p data
docker run --detach --name phin-dialin-demo --publish 127.0.0.1:8080:8000 --mount "type=bind,source=$(pwd)/data,target=/data" --env DATA_DIR=/data --env DIALIN_JWT_SECRET=change-me-to-a-long-random-value phin-dialin:demo
```

Windows (PowerShell):

```powershell
New-Item -ItemType Directory -Force data
docker run --detach --name phin-dialin-demo `
  --publish 127.0.0.1:8080:8000 `
  --mount "type=bind,source=$($PWD.Path)\data,target=/data" `
  --env DATA_DIR=/data `
  --env DIALIN_JWT_SECRET=change-me-to-a-long-random-value `
  phin-dialin:demo
```

Open <http://localhost:8080>. 8080 is the browser port; Uvicorn listens on 8000 inside the container. The database lives in the mounted `data/` folder, so it survives stopping, removing and recreating the container. After a code change: rebuild the image, then recreate the container with the same mount.

### Security

Following lecture 08 ("README: action · policy · reproducible checks · limitations") and the JWT route of the 08A walkthrough (A23–A26).

| | |
| --- | --- |
| **Protected actions** | (1) Everything with coffees, brews and recipes: only for logged-in users, and only for the user's own records. (2) Adding or changing coffees in the PHIN catalogue (`POST /api/products`, `PUT /api/products/{id}`): admins only. |
| **Policy** | Login: `POST /api/auth/token` checks the password with **pwdlib** (`PasswordHash.recommended()`, only the hash is stored) and returns a **signed JWT** (claims `sub`, `iss`, `aud`, `exp`, `scope`; HS256; key from `DIALIN_JWT_SECRET`). Every protected request: validate the token with a fixed algorithm and key, issuer, audience and expiry → **401** if anything is wrong. Permissions are set on the server: `ROLE_PERMISSIONS = {"user": {}, "admin": {"products:write"}}`, taken from the account's current role and intersected with the token scope; a missing permission → **403** before the service runs. Ownership: every coffee query is limited to the logged-in user; someone else's record answers **404**, like a missing one ("an ID locates data, it does not grant access"). New accounts always get the user role. |
| **Permitted case** | Admin `POST /api/products` → **201**, the coffee is saved and listed. The demo user reads and changes their own coffees. |
| **Rejected cases** | No token or an expired / altered / wrongly signed token → **401**. Ordinary user `POST /api/products` → **403**, nothing saved. User B opens or changes user A's coffee or brew → **404**, nothing changed. Wrong password → **401** with the same message as an unknown email. |
| **Reproducible checks** | `pytest tests/test_auth.py` (signed out, invalid tokens, user 403 / admin 201, ownership 404, password hashes); Postman folder *0 · Accounts and permissions*; by hand in `/docs`: *Authorize* with the `access_token` from `/api/auth/token`, then try `POST /api/products` as `demo@phin.local` (403) and `admin@phin.local` (201). |
| **Limitations** | Logout only forgets the token in this browser: a JWT stays valid until it expires (30 minutes); no server-side revocation. The token is kept in `localStorage`; no account recovery, password change or login throttling; admins are created by the seed, not through the API. No HTTPS locally: use the host's TLS when deployed. Without `DIALIN_JWT_SECRET` a random key is used per run. |

### Known limitations

| Area | Limitation |
| --- | --- |
| Hosting | Not publicly hosted (optional for this course); runs locally or with Docker. |
| Database | SQLite allows one writer at a time: fine for a few users, not for many. No migrations (Alembic): after changing `models.py`, delete `data/dialin.db`. |
| Accounts | No password reset or change, no login throttling; admins are created by the seed only. Logout only forgets the token in the browser; a token stays valid until it expires (30 min). See [Security](#security). |
| Data | PHIN bag sizes (250 g) and reorder links (homepage) are placeholders in `dialin_api/seed.py`. Grinder settings are free text, so they are not compared across grinders. |
| Features | Brews cannot be edited (delete and log again); one recipe per coffee and method, no recipe history; Phin and espresso only. |
| Advice | Rule-based on the latest brew only; it does not compare with earlier brews. |

### Test

```bash
pytest
```

After changing routes or schemas, update the contract with `python scripts/export_openapi.py` (a test fails if it is out of date).

**Postman:** import [`postman/phin-dialin.postman_collection.json`](postman/phin-dialin.postman_collection.json), start the app, then *Run collection*. Its 33 requests cover every operation with a success and an error case (401, 403, 404, 409, 422). Folder 0 creates a fresh test account and logs in; the token and IDs are passed between requests; the status codes and messages are checked; test coffees are deleted at the end. `baseUrl` is `http://localhost:8000/api`; change it for Codespaces.

---

## 4. Plan

### Fit with the course (assessment criteria)

| Criterion | Weight | How this project covers it |
| --- | --- | --- |
| Problem, value and scope | 15% | A real process (dialing in) with clear users, value and explicit scope. |
| Functionality and business rules | 25% | Full CRUD on coffees, brews with advice, recipe rules, stock rules (R6–R8). Validation (422) and state conflicts (409) are kept apart, as taught. |
| Architecture, API and data | 20% | Layered FastAPI backend, OpenAPI contract, related data (product → coffee → brews/recipes) in SQLite with an ORM, foreign keys and transactions. |
| Testing and security | 15% | 63 tests for every success and failure case; login with pwdlib + JWT, 401 / 403 / 404 checks, documented in [Security](#security). |
| Usability | 10% | Prefilled forms, one clear suggestion, inline errors, responsive layout, PHIN branding. |
| Documentation, reproducibility, collaboration | 15% | This README, Codespaces setup, seed data, contribution table, commits from every member. |

To keep it simple, both methods share one brew log, one recipe workflow and one advice structure; only the input fields and targets differ.

### Timeline (course schedule HS26)

| Week | Date | Work | Course milestone |
| --- | --- | --- | --- |
| CW42 | 12–18 Oct | Agree on this plan; sketches/prototype with PHIN branding; sample JSON | Catch up on the design milestone (05 Oct) |
| CW43 | 19–25 Oct | Models, JSON store, products, coffee + brew CRUD, stock rule, first tests | ORM & persistence class |
| CW44 | 26 Oct | Advice rules, recipes, low stock, OpenAPI contract | **Coaching: backend** |
| CW45–46 | 2–15 Nov | Frontend: coffee list, brew form and log, recipe and stock cards, PHIN styling | Frontend integration class (9 Nov) |
| CW47 | 16 Nov | Usability test with 2–3 people; fixes | **Coaching: integration** |
| CW48 | 23–29 Nov | User accounts, protected requests, tests | API security class |
| CW49 | 30 Nov – 6 Dec | Dockerfile; run from a clean checkout; finish README | Microservices & deployment class |
| CW50 | 07 Dec | Final review; record the presentation (max. 20 min) | **Coaching: submission readiness** |

### Coaching outcomes

| Coaching | Attended | Outcome |
| --- | --- | --- |
| 1 · Design | Yes | We discussed the project idea and how we would build it. **Agreed: the coffee dial-in app** (PHIN Dial-in), which became the basis of this plan. |
| 2 · Backend (26 Oct) | No | No coaching feedback; we continued with the plan above. |
| 3 · Integration (16 Nov) | No | No coaching feedback; we continued with the plan above. |
| 4 · Submission readiness (07 Dec) | No | No coaching feedback; we checked the final requirements against the project assessment guide ourselves (see the Submission overview). |

### Optional extensions (only if time allows)

- **QR code on PHIN bags** linking to `…/#/add?product=saigon-drip`: the phone's own camera opens it, so the app needs no scanning code.
- Advice that also compares with the previous brew.
- Alembic migrations, so the database can change without deleting it.

### Decisions

| Date | Decision | Why |
| --- | --- | --- |
| 12 Oct | Phin filter **and** espresso in the first version | PHIN sells Phin filters; many customers also brew espresso. |
| 12 Oct | Simple stock (grams left per coffee) instead of barcode scanning | Keeps the business rules (409, low stock) without camera code; QR code stays optional. |
| 12 Oct | Pick a PHIN coffee from a list to prefill "Add a coffee" | Same convenience as a scan, no extra technology. |
| 12 Oct | No brew editing; a new recipe replaces the old one | Fewer screens and rules; delete and log again instead. |
| 12 Oct | Espresso target 25–30 s at 1:2, Phin 4–6 min at about 1:7 | Standard barista guidance and PHIN's own brew guide. |
| 11 Nov | SQLite with SQLAlchemy ORM instead of the JSON file prototype | Foreign keys, cascades, constraints and transactions; still one file, no server. |
| 11 Nov | One `brews` table for both methods | One brew log and one query; method-only columns are empty for the other method. |
| 11 Nov | Ratio, advice and low stock are computed, never stored | They cannot disagree with the stored numbers. |
| 11 Nov | Plain HTML, CSS and JavaScript served by FastAPI | As taught in the course; no build step and no CORS. |
| 11 Nov | API contract generated from the code and checked by a test | The contract and the running API cannot drift apart. |
| 16 Nov | Remove the JSON prototype backend; `dialin_api` is the only backend | One code base to test, document and present. |
| 20 Dec | Login with the JWT route of lecture 08A (pwdlib hashes, PyJWT tokens) | Our frontend calls a JSON API with a Bearer token; this is the taught token route. |
| 20 Dec | Two roles: user and admin; only admins may change the PHIN catalogue (403) | A verified user is not automatically an admin (08A): one protected action with a permitted and a rejected case. |
| 20 Dec | Each user sees only their own coffees; others' records answer 404 | "An ID locates data, it does not grant access" (lecture 08); 404 does not reveal which IDs exist. |
| 20 Dec | Dockerfile and `DATA_DIR` as in lecture 09A; no public hosting | Local reproducibility is required, hosting is optional; the database stays in a mounted folder. |

### Team and responsibilities

| Member | Main responsibility | Contributions |
| --- | --- | --- |
| Pham Lac Viet Ha | Coordination, README, analysis, PHIN brand/UI, workflows, sketches, frontend | plan, design, Figma wireframes, user flow and sitemap, frontend incl. login page, SQLite version of the backend, user accounts and permissions, Dockerfile and docs with AI help, Postman collection, decisions |
| Janusz Buhler | API contract, backend, advice rules, data/persistence, stock rules, tests, deployment | first backend prototype (FastAPI skeleton, JSON store, seed data, coffee CRUD with roast-date and low-stock rules, brew logging with stock rule and advice, tests for success and error cases, OpenAPI contract and sync test), Milestone 2 README; merged the prototype with the SQLite version and removed it |

Both members review the whole project. Very unequal contributions may lead to individual grading.

### Open questions

1. Bag sizes of the PHIN coffees (250 g? 500 g?) and the product page links for the reorder button.
2. Grinder settings differ per grinder: is free text enough?
3. One personal account per user, or also a shared account (e.g. for a café)?

### Use of AI assistance

We drafted parts of this plan and the first version of the code with an AI assistant (Claude). The group reviews every part and must be able to explain it; [docs/EXPLAINED.md](docs/EXPLAINED.md) is our walkthrough.

## References

- Course material *Web-based Applications HS26*, FHNW (D. Montecchiari): teaching model, networks and APIs, app design, API design and lifecycle, API contracts and backend development.
- PHIN Kafi: brand, coffees and Phin brew guide, <https://phinkafi.ch>
- FastAPI documentation: <https://fastapi.tiangolo.com/>
- SQLAlchemy 2 ORM documentation: <https://docs.sqlalchemy.org/>
- SQLite: <https://www.sqlite.org/>
- OpenAPI Specification 3.1: <https://spec.openapis.org/oas/latest.html>

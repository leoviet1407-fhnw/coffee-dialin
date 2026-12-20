"""Seed data: the PHIN range (always) and a small demo set (only for an empty database).

Fictional local accounts for trying the app (listed in the README, like the course's
fictional Station Bar accounts): demo@phin.local (user) and admin@phin.local (admin).

Open question from the README: roast levels, bag sizes and product links are
placeholders until PHIN confirms them; change them here in one place.
"""

from datetime import date, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import sessionmaker

from .models import Brew, Coffee, Product, Recipe, User
from .security import hash_password

DEMO_EMAIL, DEMO_PASSWORD = "demo@phin.local", "phin-demo-2026"
ADMIN_EMAIL, ADMIN_PASSWORD = "admin@phin.local", "phin-admin-2026"

PRODUCTS = [
    {"id": "hanoi-haze", "name": "Hanoi Haze", "origin": "100% Vietnamese Arabica", "roast_level": "light",
     "bag_size_g": 250, "shop_url": "https://phinkafi.ch"},
    {"id": "da-lat-dawn", "name": "Da Lat Dawn", "origin": "Robusta & Arabica blend", "roast_level": "medium",
     "bag_size_g": 250, "shop_url": "https://phinkafi.ch"},
    {"id": "saigon-drip", "name": "Saigon Drip", "origin": "100% Vietnamese Robusta", "roast_level": "dark",
     "bag_size_g": 250, "shop_url": "https://phinkafi.ch"},
]


def seed_products(sessions: sessionmaker) -> None:
    """Add the PHIN range once. Products already there are left alone, so an admin's changes survive a restart."""
    with sessions.begin() as s:
        for p in PRODUCTS:
            if s.get(Product, p["id"]) is None:
                s.add(Product(**p))


def _account(s, email: str, password: str, role: str) -> User:
    user = s.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, password_hash=hash_password(password), role=role,
                    created_at=datetime.now().replace(microsecond=0))
        s.add(user)
        s.flush()
    return user


def seed_demo_account(sessions: sessionmaker) -> int:
    """Create the demo user and admin once, and give the demo user any coffee without an owner.

    Coffees without an owner come from a database made before user accounts
    existed (see db.upgrade_schema): they move to the demo user instead of
    becoming invisible.
    """
    with sessions.begin() as s:
        user = _account(s, DEMO_EMAIL, DEMO_PASSWORD, "user")
        _account(s, ADMIN_EMAIL, ADMIN_PASSWORD, "admin")
        s.execute(update(Coffee).where(Coffee.user_id.is_(None)).values(user_id=user.id))
        return user.id


def seed_demo(sessions: sessionmaker, today: date, user_id: int) -> None:
    """Two coffees with a few brews for the demo account, so the app is not empty on first start."""
    with sessions.begin() as s:
        if s.scalar(select(func.count()).select_from(Coffee)):
            return  # never touch a database that already has the user's data
        now = datetime.now().astimezone().replace(microsecond=0)

        saigon = Coffee(user_id=user_id, product_id="saigon-drip", name="Saigon Drip", origin="100% Vietnamese Robusta",
                        roast_level="dark", roast_date=today - timedelta(days=11), bag_size_g=250, grams_left=214)
        saigon.brews = [
            Brew(method="phin", dose_g=18, water_ml=140, water_temp_c=94, drip_time_s=400, grind_setting="5",
                 taste="bitter", notes="Clogged, very dark.", created_at=now - timedelta(days=2)),
            Brew(method="phin", dose_g=18, water_ml=140, water_temp_c=94, drip_time_s=190, grind_setting="7",
                 taste="sour", notes="Too quick.", created_at=now - timedelta(days=1)),
        ]

        dalat = Coffee(user_id=user_id, product_id="da-lat-dawn", name="Da Lat Dawn", origin="Robusta & Arabica blend",
                       roast_level="medium", roast_date=today - timedelta(days=20), bag_size_g=250, grams_left=40)
        shot = Brew(method="espresso", dose_g=18, yield_g=36, shot_time_s=28, grind_setting="2.4",
                    taste="balanced", rating=5, notes="Chocolate, sweet.", created_at=now - timedelta(days=3))
        dalat.brews = [
            Brew(method="espresso", dose_g=18, yield_g=36, shot_time_s=19, grind_setting="3.0",
                 taste="sour", created_at=now - timedelta(days=3, minutes=20)),
            shot,
        ]
        s.add_all([saigon, dalat])
        s.flush()
        s.add(Recipe(coffee=dalat, method="espresso", brew=shot))

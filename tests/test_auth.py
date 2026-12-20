"""Security checks, following lecture 08 / 08A A17: permitted, denied and signed-out cases.

Authentication (who are you?): register, token, 401.
Authorisation (what may you do?): 403 for missing permissions, 404 for other users' data.
"""

from datetime import date

import jwt
import pytest
from fastapi.testclient import TestClient

from dialin_api.main import create_app
from dialin_api.security import TokenSigner, hash_password, verify_password
from dialin_api.seed import ADMIN_EMAIL, ADMIN_PASSWORD

TODAY = date(2026, 11, 11)
SECRET = "test-only-secret-not-for-production"
MIA = {"email": "mia@example.com", "password": "phin-and-espresso"}
JONAS = {"email": "jonas@example.com", "password": "espresso-first"}
PHIN = {"method": "phin", "dose_g": 18, "water_ml": 130, "water_temp_c": 93, "drip_time_s": 290,
        "grind_setting": "6", "taste": "balanced"}
NEW_PRODUCT = {"id": "hue-highlands", "name": "Hue Highlands", "origin": "100% Vietnamese Arabica",
               "roast_level": "light", "bag_size_g": 250, "shop_url": "https://phinkafi.ch"}


@pytest.fixture
def client(tmp_path):
    # demo_data=True also creates the fictional admin account.
    app = create_app(f"sqlite:///{tmp_path / 'auth.db'}", demo_data=True, today=lambda: TODAY, jwt_secret=SECRET)
    return TestClient(app)


def bearer(client: TestClient, who: dict, register: bool = True) -> dict:
    if register:
        client.post("/api/auth/register", json=who)
    token = client.post("/api/auth/token", json=who).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


ADMIN = {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}


# ---- authentication -----------------------------------------------------------------------


def test_register_gives_the_user_role_and_no_password_back(client):
    res = client.post("/api/auth/register", json=MIA)
    assert res.status_code == 201
    assert res.json() == {"id": res.json()["id"], "email": "mia@example.com", "role": "user", "permissions": []}


def test_token_is_a_jwt_with_the_taught_claims(client):
    client.post("/api/auth/register", json=MIA)
    res = client.post("/api/auth/token", json=MIA)
    assert res.status_code == 200
    assert res.json()["token_type"] == "bearer"
    claims = jwt.decode(res.json()["access_token"], SECRET, algorithms=["HS256"], audience="phin-dialin-api")
    assert claims["iss"] == "phin-dialin"
    assert claims["scope"] == ""  # ordinary users have no extra permission
    assert claims["exp"] > claims["iat"]


def test_email_is_case_insensitive_and_unique(client):
    assert client.post("/api/auth/register", json=MIA).status_code == 201
    assert client.post("/api/auth/register", json={**MIA, "email": "MIA@Example.com"}).status_code == 409
    assert client.post("/api/auth/token", json={**MIA, "email": "Mia@EXAMPLE.com"}).status_code == 200


def test_weak_input_is_refused(client):
    assert client.post("/api/auth/register", json={**MIA, "password": "short"}).status_code == 422
    assert client.post("/api/auth/register", json={**MIA, "email": "not-an-email"}).status_code == 422


def test_wrong_password_and_unknown_email_look_the_same(client):
    client.post("/api/auth/register", json=MIA)
    wrong = client.post("/api/auth/token", json={**MIA, "password": "wrong-password"})
    unknown = client.post("/api/auth/token", json={"email": "nobody@example.com", "password": "whatever-1"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json() == {"detail": "Wrong email or password."}


def test_signed_out_requests_get_401(client):
    for method, path in [("GET", "/api/coffees"), ("POST", "/api/coffees"), ("GET", "/api/coffees/1"),
                         ("GET", "/api/brews/1"), ("GET", "/api/auth/me"), ("POST", "/api/products")]:
        res = client.request(method, path, json={})
        assert res.status_code == 401, (method, path)
        assert res.headers["WWW-Authenticate"] == "Bearer"


@pytest.mark.parametrize("token", [
    "made-up-token",
    TokenSigner(SECRET, clock=lambda: 1_000_000).issue(1, set())[0],          # expired long ago
    TokenSigner("another-secret").issue(1, set())[0],                         # signed with the wrong key
    jwt.encode({"sub": "1", "iss": "phin-dialin", "aud": "other-api", "exp": 4_000_000_000}, SECRET),  # wrong audience
])
def test_invalid_tokens_get_401(client, token):
    res = client.get("/api/coffees", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 401


def test_altered_token_gets_401(client):
    headers = bearer(client, MIA)
    altered = headers["Authorization"][:-4] + ("AAAA" if not headers["Authorization"].endswith("AAAA") else "BBBB")
    assert client.get("/api/coffees", headers={"Authorization": altered}).status_code == 401


def test_products_stay_public_to_read(client):
    assert client.get("/api/products").status_code == 200


# ---- authorisation: role permissions (403) --------------------------------------------------


def test_only_an_admin_may_change_the_catalogue(client):
    user, admin = bearer(client, MIA), bearer(client, ADMIN, register=False)

    denied = client.post("/api/products", headers=user, json=NEW_PRODUCT)
    assert denied.status_code == 403
    assert client.get("/api/products").json() == client.get("/api/products").json()  # nothing changed
    assert "hue-highlands" not in {p["id"] for p in client.get("/api/products").json()}

    created = client.post("/api/products", headers=admin, json=NEW_PRODUCT)
    assert created.status_code == 201
    assert created.headers["Location"] == "/api/products/hue-highlands"
    assert "hue-highlands" in {p["id"] for p in client.get("/api/products").json()}  # saved and readable

    change = {k: v for k, v in NEW_PRODUCT.items() if k != "id"} | {"bag_size_g": 500}
    assert client.put("/api/products/hue-highlands", headers=user, json=change).status_code == 403
    assert client.put("/api/products/hue-highlands", headers=admin, json=change).json()["bag_size_g"] == 500
    assert client.put("/api/products/nope", headers=admin, json=change).status_code == 404
    assert client.post("/api/products", headers=admin, json=NEW_PRODUCT).status_code == 409


def test_admin_role_is_not_taken_from_the_token_alone(client):
    """Permissions = current account role ∩ token scope: a forged scope on a user token does not help."""
    user = bearer(client, MIA)
    user_id = client.get("/api/auth/me", headers=user).json()["id"]
    forged, _ = TokenSigner(SECRET).issue(user_id, {"products:write"})
    res = client.post("/api/products", headers={"Authorization": f"Bearer {forged}"}, json=NEW_PRODUCT)
    assert res.status_code == 403


def test_admin_changes_survive_a_restart(tmp_path):
    url = f"sqlite:///{tmp_path / 'restart.db'}"
    first = TestClient(create_app(url, demo_data=True, today=lambda: TODAY, jwt_secret=SECRET))
    first.post("/api/products", headers=bearer(first, ADMIN, register=False), json=NEW_PRODUCT)
    first.put("/api/products/saigon-drip", headers=bearer(first, ADMIN, register=False),
              json={"name": "Saigon Drip", "origin": "100% Vietnamese Robusta", "roast_level": "dark",
                    "bag_size_g": 500, "shop_url": "https://phinkafi.ch"})
    second = TestClient(create_app(url, demo_data=True, today=lambda: TODAY, jwt_secret=SECRET))
    products = {p["id"]: p for p in second.get("/api/products").json()}
    assert "hue-highlands" in products
    assert products["saigon-drip"]["bag_size_g"] == 500  # the seed did not overwrite it


# ---- authorisation: ownership (an ID locates data, it does not grant access) ---------------


def test_users_only_see_their_own_coffees(client):
    mia, jonas = bearer(client, MIA), bearer(client, JONAS)
    coffee = client.post("/api/coffees", headers=mia,
                         json={"product_id": "saigon-drip", "roast_date": "2026-11-01"}).json()
    brew = client.post(f"/api/coffees/{coffee['id']}/brews", headers=mia, json=PHIN).json()

    assert client.get("/api/coffees", headers=jonas).json() == []
    # Someone else's records answer 404, exactly like missing ones: no hint that they exist.
    assert client.get(f"/api/coffees/{coffee['id']}", headers=jonas).status_code == 404
    assert client.get(f"/api/brews/{brew['id']}", headers=jonas).status_code == 404
    assert client.post(f"/api/coffees/{coffee['id']}/brews", headers=jonas, json=PHIN).status_code == 404
    assert client.put(f"/api/coffees/{coffee['id']}/recipes/phin", headers=jonas,
                      json={"brew_id": brew["id"]}).status_code == 404
    assert client.delete(f"/api/brews/{brew['id']}", headers=jonas).status_code == 404
    assert client.delete(f"/api/coffees/{coffee['id']}", headers=jonas).status_code == 404

    # Mia's data is unchanged.
    assert client.get(f"/api/coffees/{coffee['id']}", headers=mia).json()["grams_left"] == 232
    assert len(client.get(f"/api/coffees/{coffee['id']}/brews", headers=mia).json()) == 1


def test_recipe_cannot_use_another_users_brew(client):
    mia, jonas = bearer(client, MIA), bearer(client, JONAS)
    body = {"product_id": "saigon-drip", "roast_date": "2026-11-01"}
    mias = client.post("/api/coffees", headers=mia, json=body).json()
    jonass = client.post("/api/coffees", headers=jonas, json=body).json()
    mias_brew = client.post(f"/api/coffees/{mias['id']}/brews", headers=mia, json=PHIN).json()
    res = client.put(f"/api/coffees/{jonass['id']}/recipes/phin", headers=jonas, json={"brew_id": mias_brew["id"]})
    assert res.status_code == 404


# ---- passwords ---------------------------------------------------------------------------------


def test_passwords_are_stored_as_salted_library_hashes():
    first, second = hash_password("phin-and-espresso"), hash_password("phin-and-espresso")
    assert first.startswith("$argon2")
    assert "phin-and-espresso" not in first
    assert first != second  # a new salt each time
    assert verify_password("phin-and-espresso", first)
    assert not verify_password("phin-and-espress0", first)
    assert not verify_password("anything", "not-a-hash")

"""Application setup: connect the database, service, routes and frontend.

Run with:  uvicorn dialin_api.main:app --reload
"""

import os
from collections.abc import Callable
from datetime import date
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .accounts import AccountService, Forbidden, Unauthorized
from .api import router
from .db import create_tables, make_engine, make_session_factory
from .seed import seed_demo, seed_demo_account, seed_products
from .security import TokenSigner, secret_key_from_environment
from .service import Conflict, DialInService, NotFound, RuleViolation

ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"


def create_app(
    database_url: str | None = None,
    demo_data: bool | None = None,
    today: Callable[[], date] = date.today,
    jwt_secret: str | None = None,
) -> FastAPI:
    if database_url is None:
        # Lecture 09A, slide A11: the saved-data folder comes from DATA_DIR (e.g. /data in Docker).
        data_dir = Path(os.environ.get("DATA_DIR", ROOT / "data"))
        data_dir.mkdir(parents=True, exist_ok=True)
        database_url = os.environ.get("DIALIN_DATABASE_URL", f"sqlite:///{data_dir / 'dialin.db'}")
    if demo_data is None:
        demo_data = os.environ.get("DIALIN_DEMO_DATA", "1") == "1"

    app = FastAPI(
        title="PHIN Dial-in API",
        version="0.1.0",
        description="Log Phin and espresso brews, get one piece of advice per brew, save the recipe that works, "
        "and keep track of the coffee left in the bag.",
    )

    # 1. Database: create data/ and the tables if needed, then seed.
    if database_url.startswith("sqlite:///") and ":memory:" not in database_url:
        Path(database_url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    engine = make_engine(database_url)
    create_tables(engine)
    sessions = make_session_factory(engine)
    seed_products(sessions)
    if demo_data:
        demo_user_id = seed_demo_account(sessions)
        seed_demo(sessions, today(), demo_user_id)

    # 2. Services: created once and handed to every request (dependency injection, see api.get_service).
    app.state.service = DialInService(sessions, today=today)
    app.state.accounts = AccountService(sessions, TokenSigner(jwt_secret or secret_key_from_environment()))
    app.include_router(router)

    # 3. Turn service exceptions into HTTP status codes.
    def error(status_code: int):
        def handler(_request: Request, exc: Exception) -> JSONResponse:
            return JSONResponse(status_code=status_code, content={"detail": str(exc)})

        return handler

    app.add_exception_handler(NotFound, error(404))
    app.add_exception_handler(RuleViolation, error(422))
    app.add_exception_handler(Conflict, error(409))

    def unauthorized(_request: Request, exc: Exception) -> JSONResponse:
        # The WWW-Authenticate header tells the client which kind of login is expected.
        return JSONResponse(status_code=401, content={"detail": str(exc)}, headers={"WWW-Authenticate": "Bearer"})

    app.add_exception_handler(Unauthorized, unauthorized)
    app.add_exception_handler(Forbidden, error(403))

    # 4. Frontend: mounted last so /api, /docs and /openapi.json keep priority.
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
    return app


app = create_app()

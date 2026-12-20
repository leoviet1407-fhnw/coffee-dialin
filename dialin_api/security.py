"""Passwords and signed tokens, as in lecture 08 and the 08A walkthrough.

- Passwords: never stored. A maintained library (pwdlib) hashes them with a
  random salt; login calls its verify() (08A A8).
- Tokens: a signed JWT (08A A23-A26). Claims say who (sub), issued by whom
  (iss), for which API (aud), until when (exp) and which scope. The token is
  signed, not encrypted: anyone can read the claims, nobody can change them
  without the secret key.
- The key comes from the environment, never from the source (08, slide 27).
"""

import logging
import os
import secrets
import time
from collections.abc import Callable

import jwt
from pwdlib import PasswordHash

password_hash = PasswordHash.recommended()

ISSUER = "phin-dialin"
AUDIENCE = "phin-dialin-api"
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        return password_hash.verify(password, stored_hash)
    except Exception:  # an unreadable stored hash never logs anyone in
        return False


def secret_key_from_environment() -> str:
    key = os.environ.get("DIALIN_JWT_SECRET")
    if not key:
        # Fine for a local demo: a random key for this run only, so logins end on restart.
        logging.getLogger("dialin").warning("DIALIN_JWT_SECRET is not set; using a random key for this run.")
        key = secrets.token_urlsafe(32)
    return key


class TokenSigner:
    def __init__(self, key: str, minutes: int = 30, clock: Callable[[], float] = time.time):
        self.key, self.minutes, self.clock = key, minutes, clock

    def issue(self, user_id: int, scope: set[str]) -> tuple[str, int]:
        now = int(self.clock())
        claims = {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "sub": str(user_id),
            "iat": now,
            "exp": now + self.minutes * 60,
            "scope": " ".join(sorted(scope)),
        }
        return jwt.encode(claims, self.key, algorithm=ALGORITHM), claims["exp"]

    def verify(self, token: str) -> dict:
        """Fixed algorithm and key; issuer, audience and time checked. Raises jwt.InvalidTokenError."""
        return jwt.decode(
            token,
            self.key,
            algorithms=[ALGORITHM],
            audience=AUDIENCE,
            issuer=ISSUER,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )

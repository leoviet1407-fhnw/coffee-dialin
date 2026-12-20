"""Accounts, roles and permissions (lecture 08, 08A).

Authentication = who are you?  Email + password, then a signed token.
Authorisation  = what may you do?
  - Role permissions: only an admin may change the PHIN catalogue (403 otherwise).
  - Ownership: everyone sees only their own coffees (checked in service.py).

Signup, login and permission are different steps (08A A29): a new account
always gets the "user" role; roles are assigned on the server, never by the browser.
"""

from datetime import datetime, timezone

import jwt
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from .models import User
from .security import TokenSigner, hash_password, verify_password
from .service import Conflict

ROLE_PERMISSIONS = {
    "user": frozenset(),
    "admin": frozenset({"products:write"}),
}


class Unauthorized(Exception):
    """401: no valid login (missing, wrong, expired or altered token; wrong password)."""


class Forbidden(Exception):
    """403: logged in, but this account may not do this."""


class AccountService:
    def __init__(self, sessions: sessionmaker, signer: TokenSigner):
        self.sessions = sessions
        self.signer = signer

    def register(self, email: str, password: str) -> dict:
        email = email.strip().lower()
        with self.sessions.begin() as s:
            if s.scalar(select(User).where(User.email == email)):
                raise Conflict("An account with this email already exists. Log in instead.")
            user = User(email=email, password_hash=hash_password(password), role="user",
                        created_at=datetime.now().replace(microsecond=0))
            s.add(user)
            s.flush()
            return self._principal(user, ROLE_PERMISSIONS["user"])

    def login(self, email: str, password: str) -> dict:
        with self.sessions() as s:
            user = s.scalar(select(User).where(User.email == email.strip().lower()))
            # One message for unknown email and wrong password: no hint which accounts exist.
            if user is None or not verify_password(password, user.password_hash):
                raise Unauthorized("Wrong email or password.")
            token, exp = self.signer.issue(user.id, ROLE_PERMISSIONS[user.role])
            expires_at = datetime.fromtimestamp(exp, tz=timezone.utc)
            return {"access_token": token, "token_type": "bearer", "expires_at": expires_at}

    def principal(self, token: str) -> dict:
        """Validate the token, then apply the current server-side role (08A A25: account ∩ scope)."""
        try:
            claims = self.signer.verify(token)
        except jwt.ExpiredSignatureError:
            raise Unauthorized("Your login has expired. Please log in again.") from None
        except jwt.InvalidTokenError:
            raise Unauthorized("Please log in.") from None
        with self.sessions() as s:
            user = s.get(User, int(claims["sub"]))
            if user is None:
                raise Unauthorized("Please log in.")
            scope = set(claims.get("scope", "").split())
            return self._principal(user, ROLE_PERMISSIONS[user.role] & scope)

    @staticmethod
    def _principal(user: User, permissions) -> dict:
        return {"id": user.id, "email": user.email, "role": user.role, "permissions": sorted(permissions)}


def require_permission(principal: dict, permission: str) -> dict:
    if permission not in principal["permissions"]:
        raise Forbidden("Your account may not do this.")
    return principal

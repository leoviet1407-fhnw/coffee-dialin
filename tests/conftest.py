"""Test settings: a fixed signing key, so a token stays valid across app restarts in one test."""

import os

os.environ.setdefault("DIALIN_JWT_SECRET", "test-only-secret-not-for-production")

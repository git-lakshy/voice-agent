"""Tests use the real databases from .env and the offline stand-in, never a paid model.

Warning: each test reloads the mock data.
"""

import os

os.environ.update(MODEL="offline", EMBEDDING_MODEL="", LANGSMITH_TRACING="false")

import pytest  # noqa: E402

from app import db, log  # noqa: E402


@pytest.fixture
def fresh():
    db.reset()
    log.reset()

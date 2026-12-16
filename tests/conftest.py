# Written with Claude Code (Claude Opus 5.5); see docs/ai-usage.md.
"""Shared test setup: a fresh seeded SQLite file and an in-memory MongoDB per test."""

import mongomock
import pytest
from werkzeug.datastructures import MultiDict

from app import create_app
from app.db import connect, init_database


@pytest.fixture
def app(tmp_path):
    db_path = tmp_path / "test.db"
    init_database(db_path)
    return create_app(
        {
            "TESTING": True,
            "DATABASE": str(db_path),
            "MONGO_CLIENT": mongomock.MongoClient(),
            "MONGO_DB": "courtside_test",
        }
    )


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def conn(app):
    connection = connect(app.config["DATABASE"])
    yield connection
    connection.close()


@pytest.fixture
def plays(app):
    with app.app_context():
        from app.mongo import get_plays_collection

        yield get_plays_collection()


def form(**fields):
    """Build a form like the one Flask gives a view; list values become repeated fields."""
    pairs = []
    for key, value in fields.items():
        values = value if isinstance(value, list) else [value]
        pairs.extend((key, str(v)) for v in values)
    return MultiDict(pairs)

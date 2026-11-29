"""Pytest configuration ensuring project modules are importable."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(scope="session", autouse=True)
def isolate_users_books_db(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("ebooks-lv") / "users_books.db"
    with pytest.MonkeyPatch.context() as env:
        env.setenv("USERS_BOOKS_DB_PATH", str(db_path))
        yield

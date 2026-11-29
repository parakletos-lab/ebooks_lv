import sys
from types import ModuleType, SimpleNamespace

import pytest
from flask import Blueprint, Flask, g
from sqlalchemy import Column, Integer, MetaData, Table, create_engine, select

from app.routes.overrides import calibre_overrides as overrides
from app.routes.overrides.catalog_access import CatalogScope
from app.services.catalog_access import UserCatalogState


@pytest.mark.parametrize(
    "opds, identity, expected, lookups",
    [
        (True, None, [], []),
        (True, "guest", [1], [(None, None)]),
        (True, "buyer", [1, 2], [(20, "buyer@example.test")]),
        (True, "other", [1], [(21, "other@example.test")]),
        (True, "admin", [1, 2, 3], []),
        (False, "buyer", [1, 2, 3], []),
    ],
)
def test_common_filters_scope_opds_by_authenticated_principal(
    monkeypatch, opds, identity, expected, lookups
):
    metadata = MetaData()
    books = Table("books", metadata, Column("id", Integer, primary_key=True))
    engine = create_engine("sqlite://")
    with engine.begin() as conn:
        metadata.create_all(conn)
        conn.execute(books.insert(), [{"id": i} for i in range(1, 5)])

    class CalibreDB:
        def common_filters(self, allow_show_archived=False, return_all_languages=False):
            return books.c.id != 4

    cps = ModuleType("cps")
    cps.db = SimpleNamespace(Books=books.c, CalibreDB=CalibreDB)
    monkeypatch.setitem(sys.modules, "cps", cps)
    actual_lookups = []

    def build_state(*, calibre_user_id, email, is_admin):
        assert not is_admin
        actual_lookups.append((calibre_user_id, email))
        return UserCatalogState(
            is_admin=is_admin,
            is_authenticated=calibre_user_id is not None,
            purchased_book_ids={2, 4} if calibre_user_id == 20 else set(),
            free_book_ids={1},
        )

    monkeypatch.setattr(overrides, "build_catalog_state", build_state)
    overrides._patch_common_filters()
    app = Flask(__name__)
    bp = Blueprint("opds", __name__)
    route = bp if opds else app

    @route.get("/test")
    def run_query():
        # Pretend a more privileged browser session was already resolved.
        g.catalog_scope = CatalogScope.ALL
        g.catalog_state = UserCatalogState(is_admin=True)
        if identity:
            g.flask_httpauth_user = SimpleNamespace(
                id={"guest": 9, "buyer": 20, "other": 21, "admin": 22}[identity],
                email=f"{identity}@example.test",
                is_anonymous=identity == "guest",
                role_admin=lambda: identity == "admin",
            )
        with engine.connect() as conn:
            db = CalibreDB()
            ids = list(conn.execute(select(books.c.id).where(db.common_filters())).scalars())
            db.common_filters()  # A second query in the same request reuses entitlement.
        return ids

    if opds:
        app.register_blueprint(bp)
    assert app.test_client().get("/test").get_json() == expected
    assert actual_lookups == lookups

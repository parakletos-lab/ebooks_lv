"""Best-effort cache for parsed EPUB metadata. A miss never blocks review."""

import json
from collections.abc import Collection
from contextlib import contextmanager

from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.exc import SQLAlchemyError

from app.db.engine import get_engine
from app.db.models import EpubMetadataCache
from app.utils.logging import get_logger

LOG = get_logger('epub_metadata_cache')
TABLE = EpubMetadataCache.__table__
_TEXT_FIELDS = ('title', 'publisher', 'language', 'description', 'series', 'position')
_LIST_FIELDS = ('authors', 'translators', 'tags')


@contextmanager
def _connection():
    with get_engine().connect() as conn:
        previous = conn.exec_driver_sql('PRAGMA busy_timeout').scalar_one()
        conn.exec_driver_sql('PRAGMA busy_timeout = 100')
        conn.commit()
        try:
            yield conn
        finally:
            conn.rollback()
            conn.exec_driver_sql(f'PRAGMA busy_timeout = {int(previous)}')


def _valid_payload(value: object) -> bool:
    return isinstance(value, dict) and all(isinstance(value.get(key), str) for key in _TEXT_FIELDS) and all(
        isinstance(value.get(key), list) and all(isinstance(item, str) for item in value[key])
        for key in _LIST_FIELDS
    )


def get(library: str, book_id: int, fingerprint: str) -> dict | None:
    try:
        with _connection() as conn:
            raw = conn.execute(select(TABLE.c.payload).where(
                TABLE.c.library == library, TABLE.c.book_id == book_id, TABLE.c.fingerprint == fingerprint,
            )).scalar_one_or_none()
        value = json.loads(raw) if raw is not None else None
        return value if _valid_payload(value) else None
    except (SQLAlchemyError, OSError, RuntimeError, ValueError):
        LOG.debug('EPUB cache read unavailable for book %s', book_id)
        return None


def put(library: str, book_id: int, fingerprint: str, payload: dict) -> None:
    try:
        with _connection() as conn, conn.begin():
            statement = insert(TABLE).values(library=library, book_id=book_id, fingerprint=fingerprint,
                                             payload=json.dumps(payload, ensure_ascii=False))
            conn.execute(statement.on_conflict_do_update(
                index_elements=[TABLE.c.library, TABLE.c.book_id],
                set_={'fingerprint': statement.excluded.fingerprint, 'payload': statement.excluded.payload},
            ))
    except (SQLAlchemyError, OSError, RuntimeError):
        LOG.debug('EPUB cache write unavailable for book %s', book_id)


def prune(library: str, live_book_ids: Collection[int]) -> None:
    live = set(live_book_ids)
    try:
        where_library = TABLE.c.library == library
        with _connection() as conn, conn.begin():
            orphaned = set(conn.execute(select(TABLE.c.book_id).where(where_library)).scalars()) - live
            for book_id in orphaned:
                conn.execute(delete(TABLE).where(where_library, TABLE.c.book_id == book_id))
    except (SQLAlchemyError, OSError, RuntimeError):
        LOG.debug('EPUB cache cleanup unavailable')

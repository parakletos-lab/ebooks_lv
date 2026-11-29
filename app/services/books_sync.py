"""Calibre books ↔ Mozello sync helpers.

Read Calibre metadata.db for book list, mz_price custom column and mz_handle
identifier. Provides minimal read helpers plus identifier insert/delete.
"""
from __future__ import annotations
from contextlib import closing
from decimal import Decimal
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple, Set
from unicodedata import normalize
from xml.etree import ElementTree as ET
from zipfile import BadZipFile
from zlib import error as ZlibError
import hashlib, os, re, sqlite3, base64, json

from app.db.repositories import epub_metadata_cache
from app.utils.epub_metadata import describe_metadata, integer_series_position, read_epub_metadata, series_name_key
from app.utils.logging import get_logger

LOG = get_logger("books_sync")

DEFAULT_LIBRARY_ROOT = "/app/library"


def _library_root() -> str:
    return os.getenv("CALIBRE_LIBRARY_PATH", DEFAULT_LIBRARY_ROOT)


def _db_path() -> str:
    return os.path.join(_library_root(), "metadata.db")


def _connect_rw() -> sqlite3.Connection:
    path = _db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def _connect_ro() -> sqlite3.Connection:
    conn = sqlite3.connect(Path(_db_path()).resolve().as_uri() + '?mode=ro', uri=True)
    conn.row_factory = sqlite3.Row
    return conn


class _DescriptionText(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _description_text(text: str, *, search: bool = False) -> str:
    parser = _DescriptionText()
    snippet = text[:8000] if search else text
    try:
        parser.feed(snippet)
        parser.close()
    except (AssertionError, ValueError):
        return ' '.join(snippet.split())
    return ' '.join(' '.join(parser.parts).split())


def search_metadata_ids(query: str) -> list[int]:
    """Find matching books using library metadata, without touching EPUB files."""
    needle = query.strip().casefold()
    if len(needle) < 4:
        return []
    with closing(_connect_ro()) as conn:
        conn.create_function('fold', 1, lambda value: (value or '').casefold())
        conn.create_function('description_text', 1, lambda value: _description_text(value or '', search=True))
        rows = conn.execute('''
            SELECT b.id FROM books b
            WHERE instr(fold(b.title), :needle) > 0
              OR EXISTS (SELECT 1 FROM comments c WHERE c.book = b.id
                         AND instr(fold(description_text(c.text)), :needle) > 0)
              OR EXISTS (SELECT 1 FROM books_authors_link l JOIN authors a ON a.id = l.author
                         WHERE l.book = b.id AND instr(fold(a.name), :needle) > 0)
              OR EXISTS (SELECT 1 FROM books_series_link l JOIN series s ON s.id = l.series
                         WHERE l.book = b.id AND instr(fold(s.name), :needle) > 0)
              OR EXISTS (SELECT 1 FROM books_tags_link l JOIN tags t ON t.id = l.tag
                         WHERE l.book = b.id AND instr(fold(t.name), :needle) > 0)
              OR EXISTS (SELECT 1 FROM books_publishers_link l JOIN publishers p ON p.id = l.publisher
                         WHERE l.book = b.id AND instr(fold(p.name), :needle) > 0)
        ''', {'needle': needle})
        return [row['id'] for row in rows]


_EPUB_CACHE_VERSION = 2  # Bump when parsed comparison fields change.


def _epub_fingerprint(candidate: Path, book_uuid: str | None) -> str:
    stat = candidate.stat()
    identity = (_EPUB_CACHE_VERSION, book_uuid, str(candidate), stat.st_dev, stat.st_ino,
                stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    return hashlib.sha256(json.dumps(identity).encode()).hexdigest()


def prune_epub_review_cache(live_book_ids: list[int]) -> None:
    epub_metadata_cache.prune(str(Path(_library_root()).resolve()), live_book_ids)


def review_book_metadata(book_id: int) -> dict | None:
    """Compare current library values with the stored EPUB, reusing parsed metadata."""
    with closing(_connect_ro()) as conn:
        review = _review_book_metadata(conn, book_id, use_cache=True)
    if review and review.get('differences') and epub_metadata_cache.is_reviewed(
        str(Path(_library_root()).resolve()), book_id, review['revision'],
    ):
        review['reviewed'] = True
        review['changes'] = {}
    return review


def _review_book_metadata(conn: sqlite3.Connection, book_id: int, *, use_cache: bool = False) -> dict | None:
    book = conn.execute('SELECT uuid, title, path, series_index, last_modified FROM books WHERE id = ?', (book_id,)).fetchone()
    if book is None:
        return None

    def values(sql: str) -> list[str]:
        return [row[0] for row in conn.execute(sql, (book_id,)) if row[0]]

    series = values('SELECT s.name FROM series s JOIN books_series_link l ON s.id=l.series WHERE l.book=? ORDER BY l.id')
    comments = values('SELECT text FROM comments WHERE book=? LIMIT 1')
    publishers = values('SELECT p.name FROM publishers p JOIN books_publishers_link l ON p.id=l.publisher WHERE l.book=? ORDER BY l.id')
    languages = values('SELECT l.lang_code FROM languages l JOIN books_languages_link b ON l.id=b.lang_code WHERE b.book=? ORDER BY b.item_order')
    library = {
        'title': book['title'],
        'authors': values('SELECT a.name FROM authors a JOIN books_authors_link l ON a.id=l.author WHERE l.book=? ORDER BY l.id'),
        'series': series[0] if series else '',
        'position': str(book['series_index']).removesuffix('.0') if series and book['series_index'] is not None else '',
        'publisher': publishers[0] if publishers else '',
        'language': ', '.join(_normalize_language_code(code) or code for code in languages),
        'tags': values('SELECT t.name FROM tags t JOIN books_tags_link l ON t.id=l.tag WHERE l.book=? ORDER BY l.id'),
        'description': _description_text(comments[0]) if comments else '',
    }
    file = conn.execute("SELECT name FROM data WHERE book=? AND format='EPUB'", (book_id,)).fetchone()
    if file is None:
        return {'library': library, 'epub': None, 'status': 'missing'}

    try:
        root = Path(_library_root()).resolve(strict=True)
        stored_path = root / book['path'] / (file['name'] + '.epub')
        candidate = stored_path.resolve(strict=True)
        if not candidate.is_relative_to(root) or not candidate.is_file():
            return {'library': library, 'epub': None, 'status': 'unavailable'}
        fingerprint = _epub_fingerprint(candidate, book['uuid'])
        epub = epub_metadata_cache.get(str(root), book_id, fingerprint) if use_cache else None
        cache_miss = epub is None
        if cache_miss:
            epub = describe_metadata(read_epub_metadata(str(candidate)))
            epub['description'] = _description_text(epub['description'])
            epub['language'] = _normalize_language_code(epub['language']) or epub['language']
        if stored_path.resolve(strict=True) != candidate or _epub_fingerprint(candidate, book['uuid']) != fingerprint:
            return {'library': library, 'epub': None, 'status': 'unavailable'}
        if use_cache and cache_miss:
            epub_metadata_cache.put(str(root), book_id, fingerprint, epub)
    except (OSError, ValueError, RuntimeError, BadZipFile, ET.ParseError, LookupError, ZlibError):
        return {'library': library, 'epub': None, 'status': 'unavailable'}
    changes = _metadata_changes(library, epub)
    differences = _metadata_differences(library, epub)
    store = {'handle': _get_identifier(conn, book_id, 'mz'),
             'language': _normalize_language_code(languages[0]) if len(languages) == 1 else None}
    revision = hashlib.sha256(json.dumps([book_id, fingerprint, book['last_modified'], library, epub, changes, store],
                                         sort_keys=True).encode()).hexdigest()
    return {'library': library, 'epub': epub, 'status': 'ok', 'changes': changes,
            'differences': differences, 'revision': revision, 'store': store}


def _same_authors(library: list[str], epub: list[str]) -> bool:
    def clean(names):
        return [' '.join(normalize('NFC', name).split()) for name in names]

    saved, incoming = clean(library), clean(epub)
    # Match a combined creator only against the book's already separated names.
    return sorted(saved) == sorted(incoming) or (
        len(saved) > 1 and len(incoming) == 1 and incoming[0] == ', '.join(saved)
    )


def _position_key(value: str, *, stored: bool = False) -> str | Decimal:
    pattern = r'[0-9]{1,16}(?:\.[0-9]{1,16})?'
    if stored:  # SQLite REAL may be rendered in scientific notation by Python.
        pattern = r'[0-9]{1,16}(?:\.[0-9]{1,16})?(?:e[+-]?[0-9]{1,3})?'
    return Decimal(value) if re.fullmatch(pattern, value) else value


def _metadata_differences(library: dict, epub: dict) -> list[str]:
    differences = []
    if epub['authors'] and not _same_authors(library['authors'], epub['authors']):
        differences.append('authors')
    if epub['series'] and series_name_key(library['series']) != series_name_key(epub['series']):
        differences.append('series')
    if epub['position'] and _position_key(library['position'], stored=True) != _position_key(epub['position']):
        differences.append('position')
    for field in ('title', 'description', 'publisher', 'language'):
        if epub.get(field) and library.get(field) != epub[field]:
            differences.append(field)
    if epub.get('tags') and set(library.get('tags', ())) != set(epub['tags']):
        differences.append('tags')
    return differences


def keep_book_metadata(book_id: int, revision: str) -> bool:
    """Record an operator's decision for exactly the comparison they reviewed."""
    # Serialize review decisions with repair and with other Calibre edits.
    with closing(_connect_rw()) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        review = _review_book_metadata(conn, book_id)
        if not review or review.get('revision') != revision or not review.get('differences'):
            return False
        epub_metadata_cache.save_review(str(Path(_library_root()).resolve()), book_id, revision)
    return True


def _metadata_changes(library: dict, epub: dict) -> dict:
    changes = {field: epub[field] for field in ('title', 'description')
               if epub.get(field) and library.get(field) != epub[field]}
    if len(changes.get('title', '')) > 512 or any(ord(char) < 32 for char in changes.get('title', '')):
        changes.pop('title', None)
    series = epub['series']
    position = integer_series_position(epub['position'])
    if series and series_name_key(library['series']) != series_name_key(series):
        changes['series'] = series
    if series and position is not None and _position_key(library['position'], stored=True) != position:
        changes['position'] = str(position)
    return changes


def _sort_title(title: str) -> str:
    # Match the configured sort rule used by Calibre-Web's books_update trigger.
    from cps import config
    from cps.string_helper import strip_whitespaces

    match = re.search(config.config_title_regex, title, re.IGNORECASE)
    if match:
        prefix = match.group(1)
        title = title[len(prefix):] + ', ' + prefix
    return strip_whitespaces(title)


def apply_book_metadata(book_id: int, revision: str, selected: set[str]) -> dict | None:
    """Apply selected fields and return committed store text, without contacting Mozello."""
    with closing(_connect_rw()) as conn, conn:
        # Calibre requires a registered title_sort even when the title does not change.
        conn.create_function('title_sort', 1, _sort_title if 'title' in selected else lambda title: title)
        conn.execute('BEGIN IMMEDIATE')
        review = _review_book_metadata(conn, book_id)
        if not review or review.get('revision') != revision or not selected:
            return None
        if epub_metadata_cache.is_reviewed(str(Path(_library_root()).resolve()), book_id, revision, must_check=True):
            return None
        proposed = review.get('changes', {})
        if not selected <= proposed.keys():
            return None
        if 'position' in selected and 'series' in proposed and 'series' not in selected:
            return None
        changes = {field: proposed[field] for field in selected}
        store_text = {}
        if 'title' in changes:
            # File serving uses the stored path and format name, not the title.
            # Keep both stable here so a metadata write never renames or moves files.
            conn.execute('UPDATE books SET title=? WHERE id=?', (changes['title'], book_id))
            store_text['title'] = changes['title']
        if 'description' in changes:
            description = escape(changes['description'])
            found = conn.execute('UPDATE comments SET text=? WHERE book=?', (description, book_id))
            if not found.rowcount:
                conn.execute('INSERT INTO comments(book,text) VALUES (?,?)', (book_id, description))
            store_text['description'] = description
        if 'series' in changes:
            name = changes['series']
            key = series_name_key(name)
            row = next((row for row in conn.execute('SELECT id,name FROM series ORDER BY id')
                        if series_name_key(row['name']) == key), None)
            series_id = row['id'] if row else conn.execute('INSERT INTO series(name,sort) VALUES (?,?)', (name,name)).lastrowid
            conn.execute('DELETE FROM books_series_link WHERE book=?', (book_id,))
            conn.execute('INSERT INTO books_series_link(book,series) VALUES (?,?)', (book_id,series_id))
        if 'position' in changes:
            conn.execute('UPDATE books SET series_index=? WHERE id=?', (int(changes['position']), book_id))
        conn.execute("UPDATE books SET last_modified=strftime('%Y-%m-%d %H:%M:%f+00:00','now') WHERE id=?", (book_id,))
    return {**review['store'], 'text': store_text, 'title': changes.get('title')}


def _identifier_map(conn: sqlite3.Connection, type_name: str) -> Dict[int, str]:
    mapping: Dict[int, str] = {}
    try:
        for row in conn.execute("SELECT book, val FROM identifiers WHERE type=?", (type_name,)):
            value = row[1]
            if isinstance(value, str) and value.strip():
                mapping[int(row[0])] = value.strip()
    except Exception:  # pragma: no cover
        pass
    return mapping


def _language_map(conn: sqlite3.Connection) -> Dict[int, str]:
    """Return mapping of book_id -> normalized language code (first language only)."""
    mapping: Dict[int, str] = {}
    try:
        query = (
            "SELECT bll.book, l.lang_code "
            "FROM books_languages_link bll "
            "JOIN languages l ON l.id = bll.lang_code "
            "ORDER BY bll.book ASC, bll.item_order ASC"
        )
        for row in conn.execute(query):
            book_id = int(row[0])
            if book_id in mapping:
                continue
            raw = row[1]
            if isinstance(raw, str):
                mapped = _normalize_language_code(raw)
                if mapped:
                    mapping[book_id] = mapped
    except Exception:  # pragma: no cover - defensive
        pass
    return mapping


def _normalize_language_code(raw: str) -> Optional[str]:
    if not raw:
        return None
    value = raw.strip().lower()
    if not value:
        return None
    mapping = {
        "eng": "en",
        "en": "en",
        "lav": "lv",
        "lvs": "lv",
        "lv": "lv",
        "rus": "ru",
        "ru": "ru",
    }
    return mapping.get(value)


def _get_identifier(conn: sqlite3.Connection, book_id: int, type_name: str) -> Optional[str]:
    try:
        cur = conn.execute(
            "SELECT val FROM identifiers WHERE type=? AND book=? LIMIT 1",
            (type_name, book_id),
        )
        row = cur.fetchone()
        if not row:
            return None
        value = row[0]
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        return None
    except Exception:  # pragma: no cover
        return None


def _set_identifier(book_id: int, type_name: str, value: Optional[str]) -> bool:
    try:
        conn = _connect_rw()
        cleaned = (value or "").strip()
        cur = conn.execute(
            "SELECT val FROM identifiers WHERE book=? AND type=? LIMIT 1",
            (book_id, type_name),
        )
        row = cur.fetchone()
        if not cleaned:
            if row:
                conn.execute("DELETE FROM identifiers WHERE book=? AND type=?", (book_id, type_name))
                conn.commit()
            return True
        if row:
            if row[0] == cleaned:
                return True
            conn.execute("UPDATE identifiers SET val=? WHERE book=? AND type=?", (cleaned, book_id, type_name))
        else:
            conn.execute(
                "INSERT INTO identifiers (book, type, val) VALUES (?, ?, ?)",
                (book_id, type_name, cleaned),
            )
        conn.commit()
        return True
    except Exception as exc:  # pragma: no cover
        LOG.warning("_set_identifier failed type=%s book_id=%s: %s", type_name, book_id, exc)
        return False


def _mz_price_column_id(conn: sqlite3.Connection) -> Optional[int]:
    try:
        cur = conn.execute("SELECT id FROM custom_columns WHERE label = ? LIMIT 1", ("mz_price",))
        row = cur.fetchone()
        return int(row[0]) if row else None
    except Exception:
        return None


def _write_mz_price(conn: sqlite3.Connection, book_id: int, price: Optional[float]) -> bool:
    column_id = _mz_price_column_id(conn)
    if column_id is None:
        LOG.warning("mz_price column missing; cannot write price book_id=%s", book_id)
        return False
    table = f"custom_column_{column_id}"
    cleaned_price: Optional[float] = None
    if price is not None:
        try:
            cleaned_price = float(price)
        except Exception:
            cleaned_price = None
    try:
        cur = conn.execute(f"SELECT value FROM {table} WHERE book=? LIMIT 1", (book_id,))
        row = cur.fetchone()
        if cleaned_price is None:
            if row:
                conn.execute(f"DELETE FROM {table} WHERE book=?", (book_id,))
            conn.commit()
            return True
        if row:
            conn.execute(f"UPDATE {table} SET value=? WHERE book=?", (cleaned_price, book_id))
        else:
            conn.execute(f"INSERT INTO {table} (value, book) VALUES (?, ?)", (cleaned_price, book_id))
        conn.commit()
        return True
    except Exception as exc:
        LOG.warning("_write_mz_price failed book_id=%s: %s", book_id, exc)
        return False


def list_calibre_books(limit: Optional[int] = None) -> List[Dict[str, Optional[str]]]:
    conn = _connect_rw()
    price_id = _mz_price_column_id(conn)
    price_tbl = f"custom_column_{price_id}" if price_id is not None else None
    sql = "SELECT b.id, b.title FROM books b ORDER BY b.id ASC"
    if limit:
        sql += f" LIMIT {int(limit)}"
    rows = conn.execute(sql).fetchall()
    prices: Dict[int, float] = {}
    if price_tbl:
        try:
            for r in conn.execute(f"SELECT book, value FROM {price_tbl}"):
                if r[1] is not None:
                    prices[int(r[0])] = float(r[1])
        except Exception:  # pragma: no cover
            pass
    handles = _identifier_map(conn, "mz")
    relative_urls = _identifier_map(conn, "mz_relative_url")
    languages = _language_map(conn)
    out: List[Dict[str, Optional[str]]] = []
    for r in rows:
        bid = int(r[0])
        out.append({
            "book_id": bid,
            "title": r[1],
            "mz_price": prices.get(bid),
            "mz_handle": handles.get(bid),
            "mz_relative_url": relative_urls.get(bid),
            "language_code": languages.get(bid),
        })
    return out


def list_free_book_ids() -> Set[int]:
    """Return Calibre book ids where mz_price is missing or zero.

    Missing mz_price column yields empty set so callers can fall back gracefully.
    """
    free_ids: Set[int] = set()
    conn = _connect_rw()
    try:
        price_id = _mz_price_column_id(conn)
        if price_id is None:
            return free_ids
        price_tbl = f"custom_column_{price_id}"
        prices: Dict[int, Optional[float]] = {}
        for row in conn.execute(f"SELECT book, value FROM {price_tbl}"):
            try:
                prices[int(row[0])] = None if row[1] is None else float(row[1])
            except Exception:
                continue
        all_ids = [int(r[0]) for r in conn.execute("SELECT id FROM books")]
        for bid in all_ids:
            val = prices.get(bid)
            if val is None:
                free_ids.add(bid)
                continue
            try:
                if float(val) == 0:
                    free_ids.add(bid)
            except Exception:
                continue
    except Exception:  # pragma: no cover - defensive
        return free_ids
    return free_ids


def _book_path(conn: sqlite3.Connection, book_id: int) -> Optional[str]:
    try:
        cur = conn.execute("SELECT path FROM books WHERE id=? LIMIT 1", (book_id,))
        row = cur.fetchone()
        if not row:
            return None
        return row[0]
    except Exception:  # pragma: no cover
        return None


def get_cover_base64(book_id: int, max_bytes: int = 2_000_000) -> Tuple[bool, Optional[str]]:
    """Return (ok, b64_data) for the book's cover.jpg.

    - Reads library_root/<book.path>/cover.jpg if present.
    - Enforces a soft size cap (default 2MB) to avoid huge uploads.
    - Returns (False, None) if not found or exceeds cap.
    """
    try:
        conn = _connect_rw()
        rel = _book_path(conn, book_id)
        if not rel:
            return False, None
        cover_path = os.path.join(_library_root(), rel, "cover.jpg")
        if not os.path.isfile(cover_path):
            return False, None
        size = os.path.getsize(cover_path)
        if size > max_bytes:
            LOG.warning("cover too large book_id=%s size=%s cap=%s", book_id, size, max_bytes)
            return False, None
        with open(cover_path, "rb") as f:
            raw = f.read()
        b64 = base64.b64encode(raw).decode("ascii")
        return True, b64
    except Exception as exc:  # pragma: no cover
        LOG.warning("get_cover_base64 failed book_id=%s: %s", book_id, exc)
        return False, None


def get_book_description(book_id: int, max_len: int = 8000) -> Optional[str]:
    """Return Calibre book description (HTML) from comments table.

    Calibre stores long description / synopsis in `comments.text` (HTML fragment).
    We return truncated version (max_len chars) to keep Mozello payload modest.
    """
    try:
        conn = _connect_rw()
        cur = conn.execute("SELECT text FROM comments WHERE book=? LIMIT 1", (book_id,))
        row = cur.fetchone()
        if not row:
            return None
        text = row[0] or None
        if not text:
            return None
        if len(text) > max_len:
            return text[:max_len]
        return text
    except Exception as exc:  # pragma: no cover
        LOG.warning("get_book_description failed book_id=%s: %s", book_id, exc)
        return None


def set_mz_price(book_id: int, price: Optional[float]) -> bool:
    """Persist Mozello price into Calibre mz_price custom column.

    Accepts None to clear any existing value. Logs a warning if the column is missing.
    """
    try:
        conn = _connect_rw()
        return _write_mz_price(conn, book_id, price)
    except Exception as exc:  # pragma: no cover
        LOG.warning("set_mz_price failed book_id=%s: %s", book_id, exc)
        return False


def set_mz_price_for_handle(handle: str, price: Optional[float]) -> bool:
    info = lookup_book_by_handle(handle)
    if not info:
        return False
    book_id = info.get("book_id")
    if book_id is None:
        return False
    try:
        bid = int(book_id)
    except Exception:
        return False
    return set_mz_price(bid, price)


def set_mz_handle(book_id: int, handle: str) -> bool:
    """Insert or update mz handle identifier for a book."""
    return _set_identifier(book_id, "mz", handle)


def clear_mz_handle(handle: str) -> int:
    """Remove identifier rows matching handle, returns #removed."""
    try:
        conn = _connect_rw()
        cur = conn.execute("DELETE FROM identifiers WHERE type='mz' AND val=?", (handle,))
        conn.commit()
        return cur.rowcount or 0
    except Exception as exc:  # pragma: no cover
        LOG.warning("clear_mz_handle failed handle=%s: %s", handle, exc)
        return 0


def get_mz_handle_for_book(book_id: int) -> Optional[str]:
    """Return Mozello handle for a specific Calibre book if present."""
    conn = _connect_rw()
    return _get_identifier(conn, book_id, "mz")


def set_mz_relative_url(book_id: int, relative_url: Optional[str]) -> bool:
    """Persist Mozello relative storefront URL identifier for a Calibre book."""
    return _set_identifier(book_id, "mz_relative_url", relative_url)


def get_mz_relative_url_for_book(book_id: int) -> Optional[str]:
    conn = _connect_rw()
    return _get_identifier(conn, book_id, "mz_relative_url")


def set_mz_relative_url_for_handle(handle: str, relative_url: Optional[str]) -> bool:
    info = lookup_book_by_handle(handle)
    if not info:
        return False
    book_id = info.get("book_id")
    if book_id is None:
        return False
    try:
        bid = int(book_id)
    except Exception:
        return False
    return set_mz_relative_url(bid, relative_url)


def get_mz_relative_url_for_handle(handle: str) -> Optional[str]:
    info = lookup_book_by_handle(handle)
    if not info:
        return None
    book_id = info.get("book_id")
    if book_id is None:
        return None
    try:
        bid = int(book_id)
    except Exception:
        return None
    return get_mz_relative_url_for_book(bid)


def clear_mz_relative_url_for_handle(handle: str) -> bool:
    return set_mz_relative_url_for_handle(handle, None)


def get_mz_cover_picture_uids_for_book(book_id: int) -> List[str]:
    """Return Mozello picture uid(s) previously uploaded as Calibre cover for this book.

    Stored in Calibre identifiers as type 'mz_cover_uids' (JSON list).
    """
    conn = _connect_rw()
    raw = _get_identifier(conn, book_id, "mz_cover_uids")
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(v).strip() for v in parsed if isinstance(v, str) and v.strip()]
    except Exception:
        pass
    # Backward-compatible: allow single uid stored as plain string
    cleaned = raw.strip()
    return [cleaned] if cleaned else []


def set_mz_cover_picture_uids(book_id: int, uids: Optional[List[str]]) -> bool:
    cleaned: List[str] = []
    for u in (uids or []):
        if isinstance(u, str) and u.strip():
            cleaned.append(u.strip())
    if not cleaned:
        return _set_identifier(book_id, "mz_cover_uids", None)
    return _set_identifier(book_id, "mz_cover_uids", json.dumps(cleaned, separators=(",", ":")))


def get_mz_cover_picture_uids_for_handle(handle: str) -> List[str]:
    info = lookup_book_by_handle(handle)
    if not info:
        return []
    book_id = info.get("book_id")
    if book_id is None:
        return []
    try:
        bid = int(book_id)
    except Exception:
        return []
    return get_mz_cover_picture_uids_for_book(bid)


def set_mz_cover_picture_uids_for_handle(handle: str, uids: Optional[List[str]]) -> bool:
    info = lookup_book_by_handle(handle)
    if not info:
        return False
    book_id = info.get("book_id")
    if book_id is None:
        return False
    try:
        bid = int(book_id)
    except Exception:
        return False
    return set_mz_cover_picture_uids(bid, uids)


def clear_mz_cover_picture_uids_for_handle(handle: str) -> bool:
    info = lookup_book_by_handle(handle)
    if not info:
        return False
    book_id = info.get("book_id")
    if book_id is None:
        return False
    try:
        bid = int(book_id)
    except Exception:
        return False
    return set_mz_cover_picture_uids(bid, None)


def get_mz_pictures_for_book(book_id: int) -> List[Dict[str, str]]:
    """Return Mozello pictures list (uid+url) stored for this book.

    Stored in Calibre identifiers as type 'mz_pictures' (JSON list).
    """
    conn = _connect_rw()
    raw = _get_identifier(conn, book_id, "mz_pictures")
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except Exception:
        return []
    if not isinstance(parsed, list):
        return []
    out: List[Dict[str, str]] = []
    for entry in parsed:
        if not isinstance(entry, dict):
            continue
        uid = entry.get("uid")
        url = entry.get("url")
        if isinstance(uid, str) and uid.strip() and isinstance(url, str) and url.strip():
            out.append({"uid": uid.strip(), "url": url.strip()})
    return out


def set_mz_pictures(book_id: int, pictures: Optional[List[Dict[str, Any]]]) -> bool:
    """Persist Mozello pictures list (uid+url) for later display.

    Only stores uid+url, discarding any other keys.
    """
    cleaned: List[Dict[str, str]] = []
    for entry in (pictures or []):
        if not isinstance(entry, dict):
            continue
        uid = entry.get("uid")
        url = entry.get("url")
        if isinstance(uid, str) and uid.strip() and isinstance(url, str) and url.strip():
            cleaned.append({"uid": uid.strip(), "url": url.strip()})
    if not cleaned:
        return _set_identifier(book_id, "mz_pictures", None)
    return _set_identifier(book_id, "mz_pictures", json.dumps(cleaned, separators=(",", ":"), ensure_ascii=False))


def get_mz_pictures_for_handle(handle: str) -> List[Dict[str, str]]:
    info = lookup_book_by_handle(handle)
    if not info:
        return []
    book_id = info.get("book_id")
    if book_id is None:
        return []
    try:
        bid = int(book_id)
    except Exception:
        return []
    return get_mz_pictures_for_book(bid)


def set_mz_pictures_for_handle(handle: str, pictures: Optional[List[Dict[str, Any]]]) -> bool:
    info = lookup_book_by_handle(handle)
    if not info:
        return False
    book_id = info.get("book_id")
    if book_id is None:
        return False
    try:
        bid = int(book_id)
    except Exception:
        return False
    return set_mz_pictures(bid, pictures)


__all__ = [
    "list_calibre_books",
    "set_mz_handle",
    "clear_mz_handle",
    "set_mz_price",
    "set_mz_price_for_handle",
    "get_cover_base64",
    "get_book_description",
    "lookup_books_by_handles",
    "lookup_book_by_handle",
    "get_mz_handle_for_book",
    "set_mz_relative_url",
    "get_mz_relative_url_for_book",
    "set_mz_relative_url_for_handle",
    "get_mz_relative_url_for_handle",
    "clear_mz_relative_url_for_handle",
    "get_mz_cover_picture_uids_for_book",
    "set_mz_cover_picture_uids",
    "get_mz_cover_picture_uids_for_handle",
    "set_mz_cover_picture_uids_for_handle",
    "clear_mz_cover_picture_uids_for_handle",
    "get_mz_pictures_for_book",
    "set_mz_pictures",
    "get_mz_pictures_for_handle",
    "set_mz_pictures_for_handle",
]


def lookup_books_by_handles(handles: Iterable[str]) -> Dict[str, Dict[str, Optional[str]]]:
    """Return mapping of lower-case handle -> book metadata for provided handles."""
    normalized = {h.strip().lower() for h in handles if isinstance(h, str) and h.strip()}
    if not normalized:
        return {}
    conn = _connect_rw()
    placeholders = ",".join(["?"] * len(normalized))
    sql = (
        "SELECT lower(i.val) AS handle, b.id, b.title "
        "FROM identifiers i "
        "JOIN books b ON b.id = i.book "
        "WHERE i.type='mz' AND lower(i.val) IN (" + placeholders + ")"
    )
    rows = conn.execute(sql, tuple(normalized)).fetchall()
    relative_map = _identifier_map(conn, "mz_relative_url")
    lang_map = _language_map(conn)
    result: Dict[str, Dict[str, Optional[str]]] = {}
    for handle, book_id, title in rows:
        key = (handle or "").strip().lower()
        if not key:
            continue
        result[key] = {
            "handle": handle,
            "book_id": int(book_id),
            "title": title,
            "relative_url": relative_map.get(int(book_id)),
            "language_code": lang_map.get(int(book_id)),
        }
    return result


def lookup_book_by_handle(handle: str) -> Optional[Dict[str, Optional[str]]]:
    mapping = lookup_books_by_handles([handle])
    return mapping.get(handle.strip().lower() if isinstance(handle, str) else "")
"""Calibre-Web override hooks (runtime monkey patches)."""
from __future__ import annotations

from functools import wraps
from typing import Any, Callable
from xml.etree import ElementTree as ET
from zipfile import BadZipFile
from zlib import error as ZlibError

import os

from flask import abort, g, has_request_context, request
from sqlalchemy import and_, false, func

from app.routes.overrides.catalog_access import CatalogScope
from app.services.catalog_access import UserCatalogState, build_catalog_state
from app.utils.epub_metadata import import_fields, read_epub_metadata, series_name_key
from app.utils.logging import get_logger

LOG = get_logger("calibre_overrides")


def _opds_allowed_book_ids() -> set[int] | None:
	# The OPDS view's decorator sets this after the web catalog hook runs.
	# A browser session is not an OPDS identity.
	principal = g.get("flask_httpauth_user")
	if not isinstance(getattr(principal, "id", None), int):
		return set()
	guest = principal.is_anonymous
	if not guest and principal.role_admin():
		return None  # Admins keep the upstream filters only.
	state = build_catalog_state(
		calibre_user_id=None if guest else principal.id,
		email=None if guest else principal.email,
		is_admin=False,
	)
	return state.free_book_ids if guest else state.free_book_ids | state.purchased_book_ids


def _patch_common_filters() -> None:
	try:
		from cps import db as cw_db  # type: ignore
	except Exception:  # pragma: no cover
		LOG.warning("Unable to import Calibre-Web db module; common_filters patch skipped")
		return

	CalibreDB = getattr(cw_db, "CalibreDB", None)
	Books = getattr(cw_db, "Books", None)
	if not CalibreDB or not Books:
		LOG.warning("CalibreDB/Books symbols missing; cannot patch common_filters")
		return

	if getattr(CalibreDB, "_users_books_common_filters", False):  # type: ignore[attr-defined]
		return

	original: Callable[..., Any] = CalibreDB.common_filters  # type: ignore[assignment]

	def _patched(self, allow_show_archived: bool = False, return_all_languages: bool = False):  # type: ignore[override]
		base_clause = original(self, allow_show_archived, return_all_languages)
		if has_request_context() and request.blueprint == "opds":
			if "opds_allowed_book_ids" not in g:
				g.opds_allowed_book_ids = _opds_allowed_book_ids()
			allowed = g.opds_allowed_book_ids
			if allowed is None:
				return base_clause
			return and_(base_clause, Books.id.in_(sorted(allowed)) if allowed else false())
		try:
			scope = getattr(g, "catalog_scope", CatalogScope.ALL)
			state = getattr(g, "catalog_state", None)
		except RuntimeError:  # outside request context
			return base_clause
		if scope == CatalogScope.PURCHASED:
			if not isinstance(state, UserCatalogState):
				return and_(base_clause, false())
			ids = state.purchased_book_ids
			if not ids:
				return and_(base_clause, false())
			return and_(base_clause, Books.id.in_(sorted(ids)))
		if scope == CatalogScope.FREE:
			if not isinstance(state, UserCatalogState):
				return and_(base_clause, false())
			free_ids = state.free_book_ids
			if not free_ids:
				return and_(base_clause, false())
			return and_(base_clause, Books.id.in_(sorted(free_ids)))
		return base_clause

	CalibreDB.common_filters = _patched  # type: ignore[assignment]
	setattr(CalibreDB, "_users_books_common_filters", True)
	LOG.debug("Patched CalibreDB.common_filters for purchased scope filtering")


def _patch_opds_hot_feed(app: Any) -> None:
	if "opds.feed_hot" not in app.view_functions:
		return

	from cps import opds as cw_opds  # type: ignore
	from cps.usermanagement import requires_basic_auth_if_no_ano  # type: ignore

	@requires_basic_auth_if_no_ano
	def feed_hot():
		if not cw_opds.auth.current_user().check_visibility(cw_opds.constants.SIDEBAR_HOT):
			abort(404)
		try:
			offset = max(0, int(request.args.get("offset", 0)))
		except ValueError:
			abort(400)
		page_size = int(cw_opds.config.config_books_per_page)
		page = offset // page_size
		offset = page * page_size
		downloads = cw_opds.ub.Downloads
		calibre = cw_opds.calibre_db
		# The library connection also attaches the settings database with download history.
		ranked = calibre.session.query(downloads.book_id, func.count().label("download_count")).group_by(
			downloads.book_id
		).subquery()
		books = cw_opds.db.Books
		# An invisible book is not a deleted book. Filter ranks before slicing the page.
		entries = (
			calibre.generate_linked_query(cw_opds.config.config_read_column, books)
			.join(ranked, ranked.c.book_id == books.id)
			.filter(calibre.common_filters())
			.order_by(ranked.c.download_count.desc(), books.id)
			.offset(offset).limit(page_size + 1).all()
		)
		pagination = cw_opds.Pagination(page + 1, page_size, offset + len(entries))
		return cw_opds.render_xml_template("feed.xml", entries=entries[:page_size], pagination=pagination)

	app.view_functions["opds.feed_hot"] = feed_hot


def _patch_read_book_access(app: Any) -> None:
	"""Allow anonymous reading of free books.

	We avoid modifying Calibre-Web sources by replacing the registered Flask
	view function for endpoint `web.read_book`.
	"""
	try:
		from cps.usermanagement import login_required_if_no_ano  # type: ignore
		from cps.cw_login import current_user  # type: ignore
		from flask import abort, g as flask_g  # type: ignore
	except Exception:  # pragma: no cover
		LOG.warning("Unable to import Calibre-Web auth helpers; read_book patch skipped")
		return

	view_functions = getattr(app, "view_functions", None)
	if not isinstance(view_functions, dict):  # pragma: no cover
		return
	if getattr(app, "_ebookslv_read_book_patched", False):  # type: ignore[attr-defined]
		return

	original = view_functions.get("web.read_book")
	if not callable(original):
		LOG.warning("web.read_book endpoint not found; read_book patch skipped")
		return

	# Unwrap decorators applied in cps.web: login_required_if_no_ano(viewer_required(read_book))
	inner = getattr(original, "__wrapped__", None)
	if inner is None:
		LOG.warning("web.read_book has no __wrapped__; cannot patch safely")
		return
	raw = getattr(inner, "__wrapped__", None)
	if raw is None:
		LOG.warning("web.read_book inner wrapper has no __wrapped__; cannot patch safely")
		return

	def _can_view_free(book_id: Any) -> bool:
		try:
			state = getattr(flask_g, "catalog_state", None)
			exists = state is not None and hasattr(state, "is_free")
			return bool(exists and state.is_free(book_id))  # type: ignore[attr-defined]
		except Exception:
			return False

	def _patched_read_book(book_id, book_format):  # type: ignore[no-untyped-def]
		if current_user.role_viewer():
			return raw(book_id, book_format)
		if _can_view_free(book_id):
			return raw(book_id, book_format)
		abort(403)

	view_functions["web.read_book"] = login_required_if_no_ano(_patched_read_book)
	setattr(app, "_ebookslv_read_book_patched", True)
	LOG.debug("Patched web.read_book to allow anonymous free-book reading")


def _patch_serve_book_access(app: Any) -> None:
	"""Allow anonymous fetching of free-book reader assets.

	Calibre-Web serves ebook files used by the in-browser reader via
	`web.serve_book` (routes: `/show/<book_id>/<format>/...`). If we allow
	anonymous access to `/read/...` for free books, we must also allow the
	corresponding `/show/...` requests or the reader will spin forever.

	We avoid modifying Calibre-Web sources by replacing the registered Flask
	view function for endpoint `web.serve_book`.
	"""
	try:
		from cps.usermanagement import login_required_if_no_ano  # type: ignore
		from cps.cw_login import current_user  # type: ignore
		from flask import abort, g as flask_g  # type: ignore
	except Exception:  # pragma: no cover
		LOG.warning("Unable to import Calibre-Web auth helpers; serve_book patch skipped")
		return

	view_functions = getattr(app, "view_functions", None)
	if not isinstance(view_functions, dict):  # pragma: no cover
		return
	if getattr(app, "_ebookslv_serve_book_patched", False):  # type: ignore[attr-defined]
		return

	original = view_functions.get("web.serve_book")
	if not callable(original):
		LOG.warning("web.serve_book endpoint not found; serve_book patch skipped")
		return

	# Unwrap decorators applied in cps.web: login_required_if_no_ano(viewer_required(serve_book))
	inner = getattr(original, "__wrapped__", None)
	if inner is None:
		LOG.warning("web.serve_book has no __wrapped__; cannot patch safely")
		return
	raw = getattr(inner, "__wrapped__", None)
	if raw is None:
		LOG.warning("web.serve_book inner wrapper has no __wrapped__; cannot patch safely")
		return

	def _can_view_free(book_id: Any) -> bool:
		try:
			state = getattr(flask_g, "catalog_state", None)
			exists = state is not None and hasattr(state, "is_free")
			return bool(exists and state.is_free(book_id))  # type: ignore[attr-defined]
		except Exception:
			return False

	def _patched_serve_book(book_id, book_format, anyname):  # type: ignore[no-untyped-def]
		if current_user.role_viewer():
			return raw(book_id, book_format, anyname)
		if _can_view_free(book_id):
			return raw(book_id, book_format, anyname)
		abort(403)

	view_functions["web.serve_book"] = login_required_if_no_ano(_patched_serve_book)
	setattr(app, "_ebookslv_serve_book_patched", True)
	LOG.debug("Patched web.serve_book to allow anonymous free-book reading")


def _patch_default_cover_fallback() -> None:
	"""Serve ebooks.lv logo for books without a cover.

	Calibre-Web uses `cps.helper.get_cover_on_failure()` when a book has no cover.
	We monkeypatch that function to return our `logo.svg`.
	"""
	try:
		from cps import helper as cw_helper  # type: ignore
		from flask import send_file
	except Exception:  # pragma: no cover
		LOG.warning("Unable to import Calibre-Web helper; default cover patch skipped")
		return

	if getattr(cw_helper, "_ebookslv_default_cover_patched", False):  # type: ignore[attr-defined]
		return

	original = getattr(cw_helper, "get_cover_on_failure", None)
	if not callable(original):
		LOG.warning("Calibre-Web get_cover_on_failure missing; default cover patch skipped")
		return

	logo_path = os.path.abspath(
		os.path.join(os.path.dirname(__file__), "..", "..", "static", "icons", "logo.svg")
	)

	def _ebookslv_get_cover_on_failure():  # type: ignore[no-untyped-def]
		try:
			if os.path.isfile(logo_path):
				return send_file(logo_path, mimetype="image/svg+xml")
		except Exception:
			LOG.exception("Failed to serve logo.svg as default cover")
		return original()

	cw_helper.get_cover_on_failure = _ebookslv_get_cover_on_failure  # type: ignore[assignment]
	setattr(cw_helper, "_ebookslv_default_cover_patched", True)
	LOG.debug("Patched Calibre-Web default cover fallback to logo.svg")


def _patch_stats_public_access(app: Any) -> None:
	"""Keep `/stats` available for all users (anonymous/auth/admin)."""
	view_functions = getattr(app, "view_functions", None)
	if not isinstance(view_functions, dict):  # pragma: no cover
		return
	if getattr(app, "_ebookslv_stats_public_patched", False):  # type: ignore[attr-defined]
		return

	original = view_functions.get("about.stats")
	if not callable(original):
		LOG.warning("about.stats endpoint not found; public stats patch skipped")
		return

	raw = original
	seen = set()
	while hasattr(raw, "__wrapped__") and callable(getattr(raw, "__wrapped__", None)):
		if id(raw) in seen:
			break
		seen.add(id(raw))
		raw = getattr(raw, "__wrapped__")

	if raw is original:
		LOG.debug("about.stats appears undecorated; keeping existing view function")
	else:
		view_functions["about.stats"] = raw
		LOG.debug("Patched about.stats to be publicly accessible")

	setattr(app, "_ebookslv_stats_public_patched", True)


def _patch_new_epub_upload(app: Any) -> None:
	if "edit-book.upload" not in app.view_functions:
		return
	from cps import editbooks  # type: ignore
	from cps.helper import split_authors  # type: ignore

	# Only the new-book branch calls this step, before authors and paths are saved.
	original = editbooks.create_book_on_upload
	if getattr(original, "_ebookslv_epub_metadata", False):
		return

	@wraps(original)
	def import_epub(modify_date, meta):
		# The pinned EPUB parser supplies a series index (default 1); the uploader's
		# fallback has an empty one. Do not retry metadata extraction after fallback.
		if meta.extension.lower() != ".epub" or not meta.series_id:
			return original(modify_date, meta)
		try:
			creators, series = import_fields(read_epub_metadata(meta.file_path), meta.series)
		except (BadZipFile, ET.ParseError, LookupError, OSError, RuntimeError, ValueError, ZlibError):
			LOG.warning("Could not refine EPUB metadata; preserving upload metadata")
			return original(modify_date, meta)
		if creators is not None:
			authors = [author for author in split_authors(creators) if author]
			if authors:
				meta = meta._replace(author=" & ".join(authors))
		if series is None:
			return original(modify_date, meta)

		name, position = series
		result = original(modify_date, meta._replace(series_id=position))
		# Use a matching key without renaming any shared row. The first stored
		# series keeps its spelling and spacing.
		table = editbooks.db.Series
		session = editbooks.calibre_db.session
		# Calibre's SQL lower() strips accents and cannot match whitespace variants.
		candidates = session.query(table).order_by(table.id).yield_per(128)
		key = series_name_key(name)
		row = next((candidate for candidate in candidates if series_name_key(candidate.name) == key), None)
		if row is None:
			row = table(name, name)
			session.add(row)
		result[0].series.append(row)
		return result

	setattr(import_epub, "_ebookslv_epub_metadata", True)
	editbooks.create_book_on_upload = import_epub


def register_calibre_overrides(app: Any) -> None:  # pragma: no cover - glue code
	if getattr(app, "_users_books_calibre_overrides", False):  # type: ignore[attr-defined]
		return
	_patch_common_filters()
	_patch_opds_hot_feed(app)
	_patch_new_epub_upload(app)
	_patch_read_book_access(app)
	_patch_serve_book_access(app)
	_patch_default_cover_fallback()
	_patch_stats_public_access(app)
	setattr(app, "_users_books_calibre_overrides", True)


__all__ = ["register_calibre_overrides"]

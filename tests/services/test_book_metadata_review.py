import sqlite3
from xml.etree import ElementTree as ET

import pytest
from sqlalchemy import create_engine

from app.db.models import Base
from app.db.repositories import epub_metadata_cache
from app.services import books_sync


@pytest.fixture
def library(tmp_path, monkeypatch):
    root = tmp_path / 'library'
    (root / 'book').mkdir(parents=True)
    monkeypatch.setenv('CALIBRE_LIBRARY_PATH', str(root))
    with sqlite3.connect(root / 'metadata.db') as db:
        db.executescript('''
            CREATE TABLE books (id INTEGER, title TEXT, path TEXT, series_index REAL, uuid TEXT, last_modified TEXT);
            CREATE TABLE comments (book INTEGER, text TEXT);
            CREATE TABLE authors (id INTEGER, name TEXT);
            CREATE TABLE books_authors_link (id INTEGER, book INTEGER, author INTEGER);
            CREATE TABLE series (id INTEGER, name TEXT);
            CREATE TABLE books_series_link (id INTEGER, book INTEGER, series INTEGER);
            CREATE TABLE publishers (id INTEGER, name TEXT);
            CREATE TABLE books_publishers_link (id INTEGER, book INTEGER, publisher INTEGER);
            CREATE TABLE languages (id INTEGER, lang_code TEXT);
            CREATE TABLE books_languages_link (book INTEGER, lang_code INTEGER, item_order INTEGER);
            CREATE TABLE tags (id INTEGER, name TEXT);
            CREATE TABLE books_tags_link (id INTEGER, book INTEGER, tag INTEGER);
            CREATE TABLE data (book INTEGER, format TEXT, name TEXT);
            INSERT INTO books VALUES (5, 'Rīga', 'book', 1, 'sample-uuid', '2026-11-29');
            INSERT INTO comments VALUES (5, '<p>Ābeļdārza apraksts</p>');
            INSERT INTO authors VALUES (1, 'Anna Writer');
            INSERT INTO books_authors_link VALUES (1, 5, 1);
            INSERT INTO data VALUES (5, 'EPUB', 'file');
        ''')
    return root


def test_metadata_search_and_review_do_not_open_an_outside_epub(library, tmp_path, monkeypatch):
    outside = tmp_path / 'outside.epub'
    outside.write_bytes(b'Not a library book')
    (library / 'book/file.epub').symlink_to(outside)

    def no_file_read(_):
        raise AssertionError('The EPUB was opened unexpectedly')

    monkeypatch.setattr(books_sync, 'read_epub_metadata', no_file_read)
    assert books_sync.search_metadata_ids('RĪG') == []
    assert books_sync.search_metadata_ids('RĪGA') == [5]
    assert books_sync.search_metadata_ids('ĀBEĻ') == [5]
    assert books_sync.search_metadata_ids('writer') == [5]
    assert books_sync.search_metadata_ids('%%%%') == []
    assert books_sync.review_book_metadata(999) is None
    result = books_sync.review_book_metadata(5)
    assert result['status'] == 'unavailable' and result['epub'] is None
    assert result['library']['description'] == 'Ābeļdārza apraksts'
    assert 'path' not in result['library']


def test_persistent_epub_cache_reuses_parsing_but_not_old_comparison(library, tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'cache.db'}")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(epub_metadata_cache, 'get_engine', lambda: engine)
    book = library / 'book/file.epub'
    book.write_bytes(b'first revision')
    calls = []

    def parse(path):
        calls.append(path)
        return ET.fromstring('''<metadata xmlns="http://www.idpf.org/2007/opf">
            <meta id="series" property="belongs-to-collection">Fixture Series</meta>
            <meta refines="#series" property="collection-type">series</meta>
            <meta refines="#series" property="group-position">3</meta>
        </metadata>''')

    monkeypatch.setattr(books_sync, 'read_epub_metadata', parse)
    first = books_sync.review_book_metadata(5)
    assert first['changes'] == {'series': 'Fixture Series', 'position': '3'}
    engine.dispose()  # The warm result survives fresh SQLite connections.
    assert books_sync.review_book_metadata(5) == first
    assert len(calls) == 1
    with sqlite3.connect(library / 'metadata.db') as db:
        db.execute("INSERT INTO series VALUES (1, 'Fixture Series')")
        db.execute('INSERT INTO books_series_link VALUES (1,5,1)')
        db.execute('UPDATE books SET series_index=3 WHERE id=5')
    assert books_sync.review_book_metadata(5)['changes'] == {}
    assert len(calls) == 1
    assert not books_sync.apply_book_metadata(5, first['revision'], {'series'})
    assert len(calls) == 2  # A write never trusts cached OPF data.
    (book.parent / 'replacement').write_bytes(b'second revision')
    (book.parent / 'replacement').replace(book)
    assert books_sync.review_book_metadata(5)['revision'] != first['revision']
    assert len(calls) == 3
    fingerprint = books_sync._epub_fingerprint(book, 'sample-uuid')
    assert epub_metadata_cache.get(str(library), 5, fingerprint) is not None
    epub_metadata_cache.put(str(library), 5, fingerprint, {})
    assert books_sync.review_book_metadata(5)['status'] == 'ok'
    assert len(calls) == 4
    original_get = epub_metadata_cache.get

    def delete_during_hit(*args):
        value = original_get(*args)
        assert value is not None
        book.unlink()
        return value

    monkeypatch.setattr(epub_metadata_cache, 'get', delete_during_hit)
    assert books_sync.review_book_metadata(5)['status'] == 'unavailable'
    assert len(calls) == 4
    monkeypatch.setattr(epub_metadata_cache, 'get', original_get)
    with sqlite3.connect(library / 'metadata.db') as db:
        db.execute('DELETE FROM books WHERE id=5')
    assert books_sync.review_book_metadata(5) is None
    books_sync.prune_epub_review_cache([])
    assert epub_metadata_cache.get(str(library), 5, fingerprint) is None


def test_metadata_diff_ignores_format_and_library_only_values():
    library = {'authors': ['Johannes Raimers', 'Dainis Pandars'], 'series': 'Barklija komentāri', 'position': '2'}
    epub = {'authors': ['Johannes Raimers, Dainis Pandars'], 'series': 'Bārklija komentāri', 'position': '2.0', 'translators': []}
    assert books_sync._metadata_differences(library, epub) == []
    assert books_sync._metadata_differences(library, {**epub, 'series': '', 'position': '', 'authors': []}) == []
    assert books_sync._metadata_differences(library, {**epub, 'position': '1.0'}) == ['position']
    assert books_sync._metadata_changes(library, {**epub, 'position': '1.0'}) == {'position': '1'}
    assert books_sync._metadata_differences({**library, 'position': '1e-05'}, {**epub, 'position': '0.00001'}) == []
    assert books_sync._metadata_differences(library, {**epub, 'authors': ['Raimers, Johannes']}) == ['authors']


def test_keep_library_metadata_is_scoped_to_the_reviewed_revision(library, tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'cache.db'}")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(epub_metadata_cache, 'get_engine', lambda: engine)
    book = library / 'book/file.epub'
    book.write_bytes(b'first revision')
    monkeypatch.setattr(books_sync, 'read_epub_metadata', lambda _: ET.fromstring('''
        <metadata xmlns="http://www.idpf.org/2007/opf">
            <meta name="calibre:series" content="Fixture Series"/>
            <meta name="calibre:series_index" content="1.0"/>
        </metadata>'''))
    original_book = (library / 'metadata.db').read_bytes()
    first = books_sync.review_book_metadata(5)
    assert first['differences'] == ['series', 'position']
    assert books_sync.keep_book_metadata(5, first['revision'])
    engine.dispose()
    kept = books_sync.review_book_metadata(5)
    assert kept['reviewed'] and kept['changes'] == {}
    assert not books_sync.apply_book_metadata(5, first['revision'], {'series'})
    assert book.read_bytes() == b'first revision' and (library / 'metadata.db').read_bytes() == original_book
    with sqlite3.connect(library / 'metadata.db') as db:
        db.execute("UPDATE books SET last_modified='2026-11-30' WHERE id=5")
    assert not books_sync.keep_book_metadata(5, first['revision'])
    assert not books_sync.review_book_metadata(5).get('reviewed')
    second = books_sync.review_book_metadata(5)
    assert books_sync.keep_book_metadata(5, second['revision'])
    book.write_bytes(b'second revision')
    assert not books_sync.review_book_metadata(5).get('reviewed')


def test_selected_description_preserves_manual_position_and_other_fields(library, tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'cache.db'}")
    Base.metadata.create_all(engine)
    monkeypatch.setattr(epub_metadata_cache, 'get_engine', lambda: engine)
    book = library / 'book/file.epub'
    book.write_bytes(b'original bytes')
    with sqlite3.connect(library / 'metadata.db') as db:
        db.execute("INSERT INTO series VALUES (1, 'Fixture Series')")
        db.execute('INSERT INTO books_series_link VALUES (1,5,1)')
        db.execute('UPDATE books SET series_index=4 WHERE id=5')
    long_description = 'New &amp; readable ' + 'x' * 8200 + ' closing sentence.'
    monkeypatch.setattr(books_sync, 'read_epub_metadata', lambda _: ET.fromstring(f'''
        <metadata xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/">
            <dc:title>Other title</dc:title><dc:description>{long_description}</dc:description>
            <meta name="calibre:series" content="Fixture Series"/>
            <meta name="calibre:series_index" content="2.0"/>
        </metadata>'''))
    original = books_sync.review_book_metadata(5)
    for invalid in (set(), {'authors'}, {'bogus'}):
        assert books_sync.apply_book_metadata(5, original['revision'], invalid) is None
    result = books_sync.apply_book_metadata(5, original['revision'], {'description'})
    assert result['text'] == {'description': long_description}
    current = books_sync.review_book_metadata(5)
    assert current['library']['description'] == long_description.replace('&amp;', '&')
    assert current['library']['position'] == '4'
    assert current['library']['title'] == 'Rīga'
    assert current['changes'] == {'title': 'Other title', 'position': '2'}
    assert book.read_bytes() == b'original bytes'
    assert books_sync.apply_book_metadata(5, original['revision'], {'position'}) is None


def test_metadata_update_only_proposes_safe_changes():
    library = {'authors': ['Writer', 'Translator'], 'series': '', 'position': ''}
    epub = {'authors': ['Writer'], 'translators': ['Translator'], 'series': 'Series', 'position': '06'}
    assert books_sync._metadata_changes(library, epub) == {
        'series': 'Series', 'position': '6',
    }
    assert books_sync._metadata_changes(library, {**epub, 'authors': ['Someone else'], 'position': '2.2.1'}) == {'series': 'Series'}
    assert books_sync._metadata_changes(
        {'authors': ['Writer'], 'series': 'Sērija', 'position': '6'},
        {**epub, 'series': 'Serija'},
    ) == {}

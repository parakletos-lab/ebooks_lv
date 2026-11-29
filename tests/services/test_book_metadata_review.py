import sqlite3

from app.services import books_sync


def test_metadata_search_and_review_do_not_open_an_outside_epub(tmp_path, monkeypatch):
    root = tmp_path / 'library'
    book_folder = root / 'book'
    book_folder.mkdir(parents=True)
    outside = tmp_path / 'outside.epub'
    outside.write_bytes(b'Not a library book')
    (book_folder / 'file.epub').symlink_to(outside)
    monkeypatch.setenv('CALIBRE_LIBRARY_PATH', str(root))
    with sqlite3.connect(root / 'metadata.db') as db:
        db.executescript('''
            CREATE TABLE books (id INTEGER, title TEXT, path TEXT, series_index REAL);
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
            INSERT INTO books VALUES (5, 'Rīga', 'book', 1);
            INSERT INTO comments VALUES (5, '<p>Ābeļdārza apraksts</p>');
            INSERT INTO authors VALUES (1, 'Anna Writer');
            INSERT INTO books_authors_link VALUES (1, 5, 1);
            INSERT INTO data VALUES (5, 'EPUB', 'file');
        ''')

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

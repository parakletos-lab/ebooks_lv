"""Run inside the rebuilt, reserved ebookslv-qa container (writes temporary QA rows)."""

import base64
import io
import os
from pathlib import Path
import secrets
import sqlite3
import subprocess
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

BOOKS = {3, 5}  # Purchased by the seed buyer, and free, respectively.
DOWNLOAD = 1 << 1
HOT = 1 << 4
QA = Path(__file__).resolve().parent.parent


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())


def request(path, auth=None):
    headers = {}
    if auth:
        headers['Authorization'] = 'Basic ' + base64.b64encode(':'.join(auth).encode()).decode()
    req = urllib.request.Request('http://127.0.0.1:8083' + path, headers=headers)
    try:
        response = opener.open(req, timeout=7)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, response.read(5_000_000)


def feed(path, auth):
    status, body = request(path, auth)
    assert status == 200, (path, status)
    root = ET.fromstring(body)
    assert root.tag == '{http://www.w3.org/2005/Atom}feed'
    links = {link.get('href', '') for link in root.findall('.//{*}entry/{*}link')}
    return {i for i in BOOKS if any(f'/opds/download/{i}/epub/' in link.lower() for link in links)}


def acquire(book, auth, expected):
    status, body = request(f'/opds/download/{book}/epub/', auth)
    assert status == expected, (book, status, expected)
    if expected == 200:
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            assert archive.read('mimetype') == b'application/epub+zip'


def main():
    assert Path('/app/.agents/skills/qa/references/qa').resolve() == QA
    assert os.environ.get('QA_BASE_URL', '').startswith('http://127.0.0.1:')
    env = dict(line.split('=', 1) for line in (QA / 'credentials.env').read_text().splitlines()
               if line and not line.startswith('#') and '=' in line)
    db = sqlite3.connect('/app/config/app.db', timeout=5)
    orders = sqlite3.connect('file:/app/config/users_books.db?mode=ro', uri=True)
    library = sqlite3.connect('file:/app/library/metadata.db?mode=ro', uri=True)
    author = library.execute('select author from books_authors_link where book=3').fetchone()[0]

    def identity(name):
        return db.execute('select id, role, email from user where name=?', (name,)).fetchone()

    def purchased(user_id, email):
        return {row[0] for row in orders.execute(
            'select calibre_book_id from users_books where calibre_user_id=? or email=?', (user_id, email)
        )}

    def download_rows():
        return set(db.execute('select id, user_id, book_id from downloads where book_id in (3, 5)'))

    buyer = (env['QA_USER_USERNAME'], env['QA_USER_PASSWORD'])
    admin = (env['QA_ADMIN_USERNAME'], env['QA_ADMIN_PASSWORD'])
    buyer_id, original_role, buyer_email = identity(buyer[0])
    assert purchased(buyer_id, buyer_email) == {3}
    assert not original_role & DOWNLOAD
    before = download_rows()
    name = 'opdsqa' + secrets.token_hex(5)
    temp = (name, secrets.token_urlsafe(18))
    email = f'{name}@example.test'
    assert identity(name) is None
    try:
        subprocess.run(
            ['python', str(QA / 'scripts/bootstrap_non_admin_user.py')],
            env={**os.environ, 'QA_USER_USERNAME': name, 'QA_USER_PASSWORD': temp[1], 'QA_USER_EMAIL': email},
            stdout=subprocess.DEVNULL, check=True, timeout=15,
        )
        temp_id, temp_role, _ = identity(name)
        assert temp_role == original_role and not purchased(temp_id, email)
        assert request('/opds/books/letter/00', (name, 'invalid'))[0] == 401
        for label, auth, visible in (
            ('guest', None, {5}), ('buyer', buyer, BOOKS),
            ('no-order reader', temp, {5}), ('admin', admin, BOOKS),
        ):
            assert feed('/opds/books/letter/00', auth) == visible, label
            for path in ('/opds/search?query=Labyrintti', '/opds/search/Labyrintti', f'/opds/author/{author}'):
                assert feed(path, auth) == visible & {3}, (label, path)
            for book in BOOKS:
                acquire(book, auth, 200 if label == 'admin' else 401)
            print(f'{label}: book feed, search, author feed, and default download status passed', flush=True)

        with db:
            db.execute('update user set role=role|? where id in (?,?)', (DOWNLOAD, buyer_id, temp_id))
            db.execute('update user set sidebar_view=sidebar_view|? where id=?', (HOT, temp_id))
        acquire(3, buyer, 200)
        acquire(5, buyer, 200)
        acquire(3, temp, 404)
        acquire(5, temp, 200)
        ranked = download_rows()
        assert not any(user == temp_id and book == 3 for _, user, book in ranked)
        assert any(book == 3 for _, _, book in ranked) and any(book == 5 for _, _, book in ranked)
        assert feed('/opds/hot', temp) == {5}
        assert feed('/opds/hot?offset=1', temp) == {5}  # Unaligned offset uses the first page.
        assert download_rows() == ranked, 'Reading the hot feed changed download history'
        assert request('/book/3')[0] == 200
        print('Download-enabled entitlement, hot feed without mutation, and web book details passed', flush=True)
    finally:
        with db:
            db.execute('update user set role=? where id=?', (original_role, buyer_id))
            after = download_rows()
            db.executemany('delete from downloads where id=? and user_id=? and book_id=?', after - before)
            db.executemany('insert into downloads (id, user_id, book_id) values (?, ?, ?)', before - after)
            found = identity(name)
            if found:
                db.execute('delete from user where id=? and name=?', (found[0], name))
        assert download_rows() == before and identity(name) is None and identity(buyer[0])[1] == original_role
        print('QA reader role, temporary account, and test download history cleaned up', flush=True)


if __name__ == '__main__':
    main()

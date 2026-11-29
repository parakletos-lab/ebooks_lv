import pytest
from flask import Flask

from app.routes import admin_ebookslv


@pytest.mark.parametrize('handle, language, text, expected', [
    ('linked', 'lv', {'title': 'New title'}, 'unconfirmed'),
    ('linked', None, {'title': 'New title'}, 'language_missing'),
    (None, 'lv', {'title': 'New title'}, None),
    ('linked', 'lv', {}, None),
])
def test_library_result_survives_post_commit_failures(monkeypatch, handle, language, text, expected):
    app = Flask(__name__)
    admin_ebookslv.register_ebookslv_blueprint(app)
    monkeypatch.setattr(admin_ebookslv, '_require_admin_json', lambda: True)
    calls = []

    def apply(book_id, revision, fields):
        calls.append('library commit')
        assert (book_id, fields) == (47, {'title'})
        return {'handle': handle, 'language': language, 'text': text}

    def sync(*args):
        calls.append('store attempt')
        raise RuntimeError('mock error after commit')

    def refresh(_):
        raise RuntimeError('mock preview failure')

    monkeypatch.setattr(admin_ebookslv.books_sync, 'apply_book_metadata', apply)
    monkeypatch.setattr(admin_ebookslv.books_sync, 'review_book_metadata', refresh)
    monkeypatch.setattr(admin_ebookslv.mozello_service, 'update_linked_product_text', sync)
    response = app.test_client().post('/admin/ebookslv/books/api/47/metadata', json={
        'revision': '0' * 64, 'action': 'update', 'fields': ['title'],
    })
    assert response.status_code == 200
    result = response.get_json()
    assert result['status'] == 'unavailable'
    assert (result['store_sync'] or {}).get('status') == expected
    assert calls == (['library commit', 'store attempt'] if expected == 'unconfirmed' else ['library commit'])

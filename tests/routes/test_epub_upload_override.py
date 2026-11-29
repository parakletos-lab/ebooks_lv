import sys
from types import ModuleType, SimpleNamespace
from zlib import error as ZlibError

import pytest

from app.routes.overrides import calibre_overrides as overrides


@pytest.mark.parametrize('series_id, error', [
    ('1', ZlibError('damaged deflate data')),
    ('1', LookupError('unsupported encoding')),
    ('', None),
])
def test_original_upload_metadata_survives_fallback(monkeypatch, series_id, error):
    seen = []
    meta = SimpleNamespace(extension='.epub', file_path='original.epub', series='', series_id=series_id)
    result = object()
    cps = ModuleType('cps')
    helper = ModuleType('cps.helper')
    helper.split_authors = list

    def original(modify_date, original_meta):
        seen.append((modify_date, original_meta))
        return result

    def read(_):
        if error is None:
            pytest.fail('The optional read should not run after upstream fallback')
        raise error

    cps.editbooks = SimpleNamespace(create_book_on_upload=original)
    monkeypatch.setitem(sys.modules, 'cps', cps)
    monkeypatch.setitem(sys.modules, 'cps.helper', helper)
    monkeypatch.setattr(overrides, 'read_epub_metadata', read)
    overrides._patch_new_epub_upload(SimpleNamespace(view_functions={'edit-book.upload': object()}))
    assert cps.editbooks.create_book_on_upload(False, meta) is result
    assert seen == [(False, meta)]

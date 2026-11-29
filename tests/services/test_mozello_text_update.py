from types import SimpleNamespace

import pytest
from requests import Timeout

from app.services import mozello_service


@pytest.mark.parametrize('status, payload, expected', [
    (200, {'error': False}, 'synced'),
    (404, {'error': True}, 'failed'),
    (200, {'error': True}, 'failed'),
])
def test_text_update_is_one_put_and_cannot_create(monkeypatch, status, payload, expected):
    monkeypatch.setattr(mozello_service, '_api_headers', lambda: {'Authorization': 'ApiKey qa'})
    monkeypatch.setattr(mozello_service, '_throttle_wait', lambda: None)
    calls = []

    def put(url, **kwargs):
        calls.append((url, kwargs['json']))
        return SimpleNamespace(status_code=status, json=lambda: payload)

    monkeypatch.setattr(mozello_service.requests, 'put', put)
    monkeypatch.setattr(mozello_service.requests, 'post', lambda *args, **kwargs: pytest.fail('must not create'))
    assert mozello_service.update_linked_product_text('qa-book', 'lv', {'description': 'New text'}) == expected
    assert len(calls) == 1 and calls[0][0].endswith('/store/product/qa-book/')
    assert calls[0][1] == {'product': {'description': {'lv': 'New text'}}, 'options': {'text_update_mode': 'merge'}}
    assert mozello_service.update_linked_product_text('qa-book', 'xx', {'title': 'New title'}) == 'failed'
    assert len(calls) == 1


@pytest.mark.parametrize('readable, value, expected', [
    (False, None, 'unconfirmed'), (True, 'Old', 'failed'), (True, 'New title', 'synced'),
])
def test_text_update_timeout_reads_back_without_retry(monkeypatch, readable, value, expected):
    monkeypatch.setattr(mozello_service, '_api_headers', lambda: {'Authorization': 'ApiKey qa'})
    monkeypatch.setattr(mozello_service, '_throttle_wait', lambda: None)
    calls = []

    def put(*args, **kwargs):
        calls.append('put')
        raise Timeout()

    def fetch(handle, timeout):
        calls.append('get')
        return readable, {'product': {'handle': handle, 'title': {'lv': value}}}

    monkeypatch.setattr(mozello_service.requests, 'put', put)
    monkeypatch.setattr(mozello_service, 'fetch_product', fetch)
    assert mozello_service.update_linked_product_text('qa-book', 'lv', {'title': 'New title'}) == expected
    assert calls == ['put', 'get']

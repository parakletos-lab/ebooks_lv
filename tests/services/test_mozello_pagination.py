from datetime import datetime

import pytest

from app.services import mozello_service


class Response:
    status_code = 200

    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload


@pytest.mark.parametrize("kind", ["products", "orders"])
def test_pagination_follows_versioned_paths_and_throttles_each_request(monkeypatch, kind):
    base = "https://api.mozello.com/v1"
    monkeypatch.setattr(mozello_service.config, "mozello_api_base", lambda: base)
    monkeypatch.setattr(mozello_service, "_api_headers", lambda: {"Authorization": "secret"})
    calls, throttles = [], []
    monkeypatch.setattr(mozello_service, "_throttle_wait", lambda: throttles.append(True))
    if kind == "products":
        pages = [
            {"products": [{"handle": "one", "title": "One"}], "next_page_uri": "/v1/store/products/?page_size=1&page_start=1"},
            {"products": [{"handle": "two", "title": "Two"}]},
        ]
    else:
        pages = [
            {"orders": [{"id": 1, "payment_status": "paid"}], "next_page_uri": "/v1/store/orders/?page_size=1&page_start=1&filter=created_at%3E%3D2024-01-01"},
            {"orders": [{"id": 2, "payment_status": "paid"}, {"id": 3, "payment_status": "unpaid"}]},
        ]

    def get(url, **kwargs):
        calls.append((url, kwargs))
        return Response(pages[len(calls) - 1])

    monkeypatch.setattr(mozello_service.requests, "get", get)
    if kind == "products":
        ok, result = mozello_service.list_products_full(page_size=1)
        assert [item["handle"] for item in result["products"]] == ["one", "two"]
    else:
        ok, result = mozello_service.fetch_paid_orders(page_size=1, start_date=datetime(2024, 1, 1))
        assert [item["id"] for item in result["orders"]] == [1, 2]
    assert ok and result["count"] == 2 and result["pages"] == 2
    assert calls[1][0] == base.removesuffix('/v1') + pages[0]["next_page_uri"]
    assert len(throttles) == len(calls) == 2
    assert all(call[1]["headers"] == {"Authorization": "secret"} for call in calls)


def test_pagination_preserves_unversioned_path_and_rejects_external_urls(monkeypatch):
    monkeypatch.setattr(mozello_service.config, "mozello_api_base", lambda: "https://api.mozello.com/v1/")
    assert mozello_service._pagination_url("/store/products/?page_start=1") == "https://api.mozello.com/v1/store/products/?page_start=1"
    for uri in ("https://evil.example/path", "//evil.example/path"):
        with pytest.raises(ValueError):
            mozello_service._pagination_url(uri)

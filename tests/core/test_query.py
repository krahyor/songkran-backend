import pytest
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from core.pagination import ListPagination
from core.query import read_search_query


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("", ""),
        ("?q=+++", ""),
        ("?q=+tea+&q=coffee", "tea"),
        ("?q=กาแฟ+%26+C%2B%2B", "กาแฟ & C++"),
        ("?q=&q=ignored", ""),
    ],
)
def test_search_uses_only_the_first_q_in_the_url(query, expected):
    request = Request(APIRequestFactory().get(f"/{query}"))
    assert read_search_query(request) == expected


@pytest.mark.parametrize("url", ["/", "/?q=also-ignored"])
def test_post_does_not_supply_a_search_term(url):
    request = Request(APIRequestFactory().post(url, {"q": "ignored"}, format="json"))
    assert read_search_query(request) == ""


def test_get_ignores_body_and_cookies():
    factory = APIRequestFactory()
    factory.cookies["q"] = "cookie"
    request = Request(factory.generic("GET", "/ignored/", b'{"q":"body"}', content_type="application/json"))
    assert read_search_query(request) == ""


def test_pagination_keeps_search_and_limits_page_size():
    request = Request(APIRequestFactory().get("/", {"q": "tea", "page_size": 500}))
    paginator = ListPagination()
    page = paginator.paginate_queryset(range(105), request)
    assert len(page) == 100
    response = paginator.get_paginated_response(page)
    assert response.data["count"] == 105
    assert response.data["previous"] is None
    assert "q=tea" in response.data["next"]
    assert "page=2" in response.data["next"]


def test_default_page_size():
    assert len(ListPagination().paginate_queryset(range(35), Request(APIRequestFactory().get("/")))) == 20

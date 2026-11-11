import pytest

from app.models import Service
from app.search import search_services


@pytest.fixture
def catalog(app):
    return Service.active_sorted()


def names(services):
    return {s.name for s in services}


def test_empty_search_returns_everything(catalog):
    results, _, _ = search_services("", catalog)
    assert len(results) == len(catalog)


@pytest.mark.parametrize(
    "query, expected",
    [
        ("haircut", "Men's haircut"),
        ("corte", "Women's haircut"),  # Portuguese keyword
        ("MANICURE", "Manicure"),  # case
        ("manicur", "Manicure"),  # unfinished word
        ("sobrancelha", "Eyebrow design"),
        ("massagem", "Relaxing massage"),
        ("unhas", "Gel nails"),  # plural
        ("hidratacao", "Hydration treatment"),  # no accent
    ],
)
def test_search_finds_services(catalog, query, expected):
    results, _, _ = search_services(query, catalog)
    assert expected in names(results)


def test_unknown_activity_gives_no_results(catalog):
    results, suggestions, did_you_mean = search_services("tattoo", catalog)
    assert results == [] and suggestions == [] and did_you_mean is None


def test_typo_suggests_the_right_word(catalog):
    results, suggestions, did_you_mean = search_services("masage", catalog)
    assert results == []
    assert did_you_mean == "massage"
    assert "Relaxing massage" in names(suggestions)


def test_partial_match_suggests_related_services(catalog):
    results, suggestions, _ = search_services("beard tattoo", catalog)
    assert results == []
    assert "Beard trim" in names(suggestions)

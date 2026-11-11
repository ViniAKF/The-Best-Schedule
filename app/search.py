"""Service search that forgives accents, plurals, Portuguese terms and small typos."""
import difflib
import re
import unicodedata


def normalize(text):
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return text.lower()


def _words(text):
    return [w for w in re.split(r"[^a-z0-9]+", normalize(text)) if len(w) >= 2]


def _stem(word):
    # "nails" -> "nail", "massages" -> "massage"; good enough for a service menu
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def _haystack(service):
    return " ".join(
        [service.name, service.description, service.keywords, service.area.name]
    )


def _matches(service, terms):
    words = {_stem(w) for w in _words(_haystack(service))}
    return all(any(w.startswith(term) for w in words) for term in terms)


def search_services(query, services):
    """Return (results, suggestions, did_you_mean).

    results: services matching every word of the query.
    suggestions: when nothing matches, services that are close to what was typed.
    did_you_mean: the corrected words, when the suggestions come from a typo fix.
    """
    terms = [_stem(w) for w in _words(query)]
    if not terms:
        return list(services), [], None

    results = [s for s in services if _matches(s, terms)]
    if results:
        return results, [], None

    # Nothing with every word: try services matching any of the words
    partial = [s for s in services if any(_matches(s, [t]) for t in terms)]
    if partial:
        return [], partial[:6], None

    # Still nothing: probably a typo. Compare against the words the catalog knows.
    vocabulary = sorted({_stem(w) for s in services for w in _words(_haystack(s))})
    fixed = []
    for term in terms:
        close = difflib.get_close_matches(term, vocabulary, n=1, cutoff=0.7)
        if close:
            fixed.append(close[0])
    if fixed:
        suggestions = [s for s in services if any(_matches(s, [t]) for t in fixed)]
        return [], suggestions[:6], " ".join(fixed)
    return [], [], None

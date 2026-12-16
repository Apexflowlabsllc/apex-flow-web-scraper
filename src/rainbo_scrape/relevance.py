"""Shared, deterministic retrieval quality layer. No model or paid provider is required.

Rerank a bounded candidate pool, retain the provider's order for unknown intent, and
never turn a failed search into invented results. URLs are checked, not opened here.
"""
import html
import math
import re
from urllib.parse import unquote, urlsplit

from .policy import ScrapeError, canonical_url, check_url

_WORD = re.compile(r"[^\W_]+", re.UNICODE)
_OPERATOR = re.compile(r'["]|(?:^|\s)(?:[+-]\S|(?:site|filetype|ext|intitle|inurl|inbody|inpage|lang|language|loc|location|before|after):)|\b(?:AND|OR|NOT)\b')
_STOP = frozenset("""
a an and are as at be been by can could do does for from get give had has have how i
in into is it its me my need of on or our please should show so tell than that the their
them then there these they this those to up use using was we were what when where which
who will with would you your want find look search research about information details
""".split())
_LEAD = re.compile(r"^(?:please\s+)?(?:i (?:need|want) (?:you )?to\s+|can you\s+|could you\s+|"
                   r"(?:find|search for|look up|research|show me|give me|tell me about)\s+)", re.I)
_OUTPUT = re.compile(r"(?:[.;\n]\s*|,\s*)(?:then\s+)?(?:return|format|summarize|write|output|"
                     r"provide (?:a|an|the) (?:table|report|summary))\b", re.I)
_TAG = re.compile(r"</?(?:b|strong|em|i|mark)>", re.I)


def clean_text(value):
    return html.unescape(_TAG.sub("", value)) if isinstance(value, str) else ""


def words(text):
    return _WORD.findall(clean_text(text).casefold())


def terms(text, limit=24):
    # Search modifiers are constraints for the provider, not positive topic words.
    text = re.sub(r"(?i)(?:^|\s)(?:(?:site|filetype|ext|intitle|inurl|inbody|inpage|lang|language|loc|location|before|after):\S+|-\S+)", " ", text)
    return list(dict.fromkeys(w for w in words(text) if w not in _STOP))[:limit]


def planned_query(goal, max_length=300):
    """Keep exact short/advanced queries; remove only recognizable task scaffolding.

    Agent goals may be 2,000 characters but search engines accept far less. Cut at a
    word boundary; preserve negation, symbols, dates, quoted phrases and named entities.
    """
    text = " ".join(goal.split())
    if not _OPERATOR.search(text):
        match = _OUTPUT.search(text)
        if match and len(terms(text[:match.start()])) >= 2:
            text = text[:match.start()]
        for _ in range(2):
            text = _LEAD.sub("", text, count=1)
        text = re.sub(r"^(?:what (?:is|are)|how (?:do|does|can|to))\s+", "", text, flags=re.I)
        text = text.strip(" ?.,;") or " ".join(goal.split())
    if len(text) > max_length:
        text = text[:max_length]
        if " " in text and not goal[max_length:max_length + 1].isspace():
            text = text.rsplit(" ", 1)[0]
        # Do not send half a quoted search expression.
        if text.count('"') % 2:
            text = text.rsplit('"', 1)[0].rstrip() or text.replace('"', "")
    return text or goal[:max_length]


def targeted_query(query, *, include=(), exclude=(), categories=()):
    """Use documented search operators before applying strict result-side filters.

    Only append valid domain literals. For multiple includes, keep provider recall
    rather than relying on experimental boolean operator precedence.
    """
    suffix = []
    def valid_domain(domain):
        return bool(re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?\.[a-z0-9-]+", domain))
    if len(include) == 1 and valid_domain(include[0]):
        suffix.append("site:" + include[0])
    for domain in exclude:
        if valid_domain(domain):
            suffix.append("NOT site:" + domain)
    if categories == ["pdf"]:
        suffix.append("filetype:pdf")
    final = query
    for modifier in suffix:
        if len(final) + len(modifier) + 1 <= 300:
            final += " " + modifier
    return final


def candidate_count(limit):
    """Fill the already-paid 10-result block; never add search calls or credits."""
    return min(20, ((limit + 9) // 10) * 10)


def _key(url):
    # Dedup tracking variants without rewriting the result URL or signed query string.
    value = canonical_url(check_url(url))
    parsed = urlsplit(value)
    return (parsed.hostname.removeprefix("www."), parsed.port, parsed.path or "/", parsed.query)


def _fields(row):
    title = clean_text(row.get("title") or row.get("name"))[:2000]
    snippet = clean_text(row.get("snippet") or row.get("description"))[:6000]
    path = unquote(urlsplit(row["url"]).path)[:4096]
    return title, snippet, path


def _score(query_terms, title, snippet, path, weights=None):
    if not query_terms:
        return 0.0
    weights = weights or {term: 1.0 for term in query_terms}
    fields = [set(words(value)) for value in (title, snippet, path)]
    total = sum(weights.values())
    coverage = sum(weights[t] for t in query_terms if any(t in f for f in fields)) / total
    # Title and URL matches are stronger signals than incidental snippet words.
    field_score = sum(weights[t] * (3.0 if t in fields[0] else 1.6 if t in fields[2]
                                    else 1.0 if t in fields[1] else 0.0)
                      for t in query_terms) / total
    phrase = " ".join(query_terms)
    exact = len(query_terms) > 1 and phrase in (" " + " ".join(words(title)) + " ")
    return 5.0 * coverage + field_score + (1.3 if exact else 0.0)


def relevance(query, *, title="", snippet="", path=""):
    """Comparable local relevance; zero means no lexical evidence, not proven irrelevance."""
    return _score(terms(query) or list(dict.fromkeys(words(query)))[:24], title, snippet, path)


def rank_results(query, rows, limit, *, source="web", predicate=None):
    """Validate and deduplicate before taking the top K; preserve ordinary result shapes.

    The original provider rank is a prior. Lexical evidence reorders results, and a
    modest host diversity penalty avoids letting one site dominate close matches.
    News/images keep their provider's modality-specific ranking.
    """
    pool, seen = [], set()
    for position, row in enumerate(rows or []):
        if not isinstance(row, dict) or not isinstance(row.get("url"), str):
            continue
        try:
            key = _key(row["url"])
            if key in seen or (predicate and not predicate(row)):
                continue
            title, snippet, path = _fields(row)
        except (ScrapeError, ValueError, UnicodeError):
            continue
        seen.add(key)
        value = dict(row)
        for name in ("title", "snippet", "description"):
            if name in value:
                value[name] = clean_text(value[name])
        pool.append((position, key[0], value, title, snippet, path))
    if source != "web" or not pool:
        return [item[2] for item in pool[:limit]]
    query_terms = terms(query)
    vocab = [set(words(" ".join(candidate[3:]))) for candidate in pool]
    weights = {t: 1.0 + math.log((len(pool) + 1) / (1 + sum(t in v for v in vocab)))
               for t in query_terms}
    scored = [(_score(query_terms, title, snippet, path, weights) + 1.5 / (1 + pos / 3),
               pos, host, row) for pos, host, row, title, snippet, path in pool]
    result, hosts = [], {}
    while scored and len(result) < limit:
        best = max(range(len(scored)), key=lambda i: (
            scored[i][0] - 0.8 * min(3, hosts.get(scored[i][2], 0)), -scored[i][1]))
        _, _, host, row = scored.pop(best)
        hosts[host] = hosts.get(host, 0) + 1
        result.append(row)
    return result


def best_excerpt(text, query, limit=1200):
    """Select relevant passages from the whole extracted page, not just its opening."""
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    ts = terms(query)
    if not ts:
        return text[:limit]
    # Bounded windowing covers the full engine result; preserve verbatim evidence.
    best_score, best_start = -1.0, 0
    for start in range(0, len(text), max(1, limit // 2)):
        window = text[start:start + limit]
        tokens = set(words(window))
        score = sum(t in tokens for t in ts)
        if score > best_score:
            best_score, best_start = score, start
    if best_start > 0 and not text[best_start - 1].isspace():
        boundary = text.find(" ", best_start, min(len(text), best_start + 80))
        if boundary != -1:
            best_start = boundary + 1
    excerpt = text[best_start:best_start + limit].strip()
    return excerpt


def saved_match(query):
    """FTS5 expression: meaningful terms, at least two for multi-term queries."""
    from itertools import combinations
    tokens = terms(query, 8) or list(dict.fromkeys(words(query)))[:8]
    if not tokens:
        return ""
    quoted = ['"' + word + '"' for word in tokens]
    if len(quoted) == 1:
        return quoted[0]
    return " OR ".join("(" + " AND ".join(pair) + ")" for pair in combinations(quoted, 2))

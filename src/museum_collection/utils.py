"""Date, money, text and identifier helpers (stdlib only)."""
import re
import unicodedata
from datetime import date, timedelta

from .errors import ValidationError


def parse_date(value, field="date"):
    """Parse an ISO date string (or pass through a date) strictly."""
    if isinstance(value, date):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} must be an ISO date string")
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        raise ValidationError(f"{field} is not a valid ISO date: {value!r}") from None


def format_date(value):
    return parse_date(value).isoformat()


def add_days(value, days):
    return parse_date(value) + timedelta(days=int(days))


def add_years(value, years):
    d = parse_date(value)
    try:
        return d.replace(year=d.year + int(years))
    except ValueError:  # 29 February
        return d.replace(year=d.year + int(years), day=28)


def ranges_overlap(start_a, end_a, start_b, end_b):
    """Inclusive date-range overlap test."""
    return parse_date(start_a) <= parse_date(end_b) and parse_date(start_b) <= parse_date(end_a)


def days_between(start, end):
    return (parse_date(end) - parse_date(start)).days


def format_money(cents, currency="USD"):
    if not isinstance(cents, int) or isinstance(cents, bool):
        raise ValidationError("amount must be integer cents")
    sign = "-" if cents < 0 else ""
    whole, frac = divmod(abs(cents), 100)
    return f"{sign}{currency} {whole:,}.{frac:02d}"


def percent_of(cents, percent):
    return (int(cents) * int(percent) + 50) // 100


def normalize_text(value):
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text).strip().lower()


def slugify(value):
    text = normalize_text(value)
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text or "item"


def clean_tags(tags):
    seen, out = set(), []
    for tag in tags or []:
        cleaned = normalize_text(tag)
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out


class IdGenerator:
    """Deterministic sequential ids such as ``art-0007``."""

    def __init__(self):
        self._counters = {}

    def next(self, prefix):
        self._counters[prefix] = self._counters.get(prefix, 0) + 1
        return f"{prefix}-{self._counters[prefix]:04d}"

    def observe(self, identifier):
        match = re.match(r"^([a-z]+)-(\d+)$", str(identifier))
        if match:
            prefix, number = match.group(1), int(match.group(2))
            if number > self._counters.get(prefix, 0):
                self._counters[prefix] = number

    def snapshot(self):
        return dict(self._counters)

    def restore(self, counters):
        self._counters = {str(k): int(v) for k, v in (counters or {}).items()}

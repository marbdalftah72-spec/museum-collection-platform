"""Field-level and cross-field validation helpers."""
import re

from .constants import (
    ARTIFACT_STATUSES, CATEGORIES, CONDITIONS, DONATION_PURPOSES,
    MAX_TAGS_PER_ARTIFACT, MAX_YEAR, MEMBERSHIP_TIERS, MIN_YEAR,
    PROVENANCE_TYPES,
)
from .errors import ValidationError
from .utils import parse_date

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
ACCESSION_RE = re.compile(r"^\d{4}\.\d{1,6}$")


def require_text(value, field, max_length=300):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{field} is required")
    value = value.strip()
    if len(value) > max_length:
        raise ValidationError(f"{field} exceeds {max_length} characters")
    return value


def optional_text(value, field, max_length=2000):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be text")
    if len(value) > max_length:
        raise ValidationError(f"{field} exceeds {max_length} characters")
    return value.strip()


def require_int(value, field, minimum=None, maximum=None):
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValidationError(f"{field} must be an integer")
    if minimum is not None and value < minimum:
        raise ValidationError(f"{field} must be at least {minimum}")
    if maximum is not None and value > maximum:
        raise ValidationError(f"{field} must be at most {maximum}")
    return value


def require_number(value, field, minimum=None):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValidationError(f"{field} must be a number")
    if minimum is not None and value < minimum:
        raise ValidationError(f"{field} must be at least {minimum}")
    return float(value)


def require_choice(value, field, choices):
    if value not in choices:
        raise ValidationError(f"{field} must be one of: {', '.join(choices)}")
    return value


def validate_email(value):
    value = require_text(value, "email", 254)
    if not EMAIL_RE.match(value):
        raise ValidationError(f"email is not valid: {value!r}")
    return value.lower()


def validate_year(value, field="year"):
    return require_int(value, field, MIN_YEAR, MAX_YEAR)


def validate_date_range(start, end, start_field="start_date", end_field="end_date"):
    start_d, end_d = parse_date(start, start_field), parse_date(end, end_field)
    if end_d < start_d:
        raise ValidationError(f"{end_field} must not be before {start_field}")
    return start_d, end_d


def validate_accession(value):
    value = require_text(value, "accession_number", 20)
    if not ACCESSION_RE.match(value):
        raise ValidationError("accession_number must look like YYYY.NNNN")
    return value


def validate_artifact_fields(data):
    out = dict(data)
    out["title"] = require_text(out.get("title"), "title")
    out["category"] = require_choice(out.get("category"), "category", CATEGORIES)
    out["medium"] = require_text(out.get("medium"), "medium")
    out["year_created"] = validate_year(out.get("year_created"), "year_created")
    out["value_cents"] = require_int(out.get("value_cents", 0), "value_cents", 0)
    out["weight_kg"] = require_number(out.get("weight_kg", 0), "weight_kg", 0)
    out["condition"] = require_choice(out.get("condition", "Good"), "condition", CONDITIONS)
    out["status"] = require_choice(out.get("status", "InStorage"), "status", ARTIFACT_STATUSES)
    out["description"] = optional_text(out.get("description", ""), "description")
    tags = out.get("tags") or []
    if not isinstance(tags, (list, tuple)):
        raise ValidationError("tags must be a list")
    if len(tags) > MAX_TAGS_PER_ARTIFACT:
        raise ValidationError(f"at most {MAX_TAGS_PER_ARTIFACT} tags are allowed")
    if out.get("accession_number"):
        out["accession_number"] = validate_accession(out["accession_number"])
    return out


def validate_artist_fields(data):
    out = dict(data)
    out["name"] = require_text(out.get("name"), "name")
    for field in ("birth_year", "death_year"):
        if out.get(field) is not None:
            out[field] = validate_year(out[field], field)
    if out.get("birth_year") and out.get("death_year") and out["death_year"] < out["birth_year"]:
        raise ValidationError("death_year must not be before birth_year")
    out["nationality"] = optional_text(out.get("nationality", ""), "nationality", 120)
    out["biography"] = optional_text(out.get("biography", ""), "biography")
    return out


def validate_tier(value):
    if value not in MEMBERSHIP_TIERS:
        raise ValidationError(f"tier must be one of: {', '.join(MEMBERSHIP_TIERS)}")
    return value


def validate_purpose(value):
    return require_choice(value, "purpose", DONATION_PURPOSES)


def validate_provenance_type(value):
    return require_choice(value, "event_type", PROVENANCE_TYPES)

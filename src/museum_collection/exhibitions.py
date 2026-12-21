"""Exhibition scheduling with gallery and artifact conflicts."""
from .errors import ConflictError, ValidationError
from .models import Exhibition
from .utils import parse_date, ranges_overlap
from .validation import optional_text, require_int, require_text, validate_date_range


class ExhibitionService:
    def __init__(self, repo, catalog):
        self.repo = repo
        self.catalog = catalog

    def create_exhibition(self, name, gallery_id, start_date, end_date,
                          curator="", description="", ticket_price_cents=0,
                          artifact_ids=None, exhibition_id=None):
        self.catalog.get_gallery(gallery_id)
        start, end = validate_date_range(start_date, end_date)
        for other in self.repo.list("exhibitions"):
            if other.gallery_id == gallery_id and ranges_overlap(
                    start, end, other.start_date, other.end_date):
                raise ConflictError(
                    f"gallery {gallery_id} already hosts {other.name!r} "
                    f"from {other.start_date} to {other.end_date}")
        chosen = list(dict.fromkeys(artifact_ids or []))
        for artifact_id in chosen:
            self._check_artifact_free(artifact_id, start, end, exclude=None)
        exhibition = Exhibition(
            id=exhibition_id or self.repo.next_id("exhibitions"),
            name=require_text(name, "name"), gallery_id=gallery_id,
            start_date=start.isoformat(), end_date=end.isoformat(),
            curator=optional_text(curator, "curator", 200),
            description=optional_text(description, "description"),
            ticket_price_cents=require_int(ticket_price_cents, "ticket_price_cents", 0),
            artifact_ids=chosen,
        )
        return self.repo.add("exhibitions", exhibition)

    def _check_artifact_free(self, artifact_id, start, end, exclude):
        artifact = self.catalog.get_artifact(artifact_id)
        if artifact.status in ("OnLoan", "Retired", "InConservation"):
            raise ConflictError(
                f"artifact {artifact_id} is {artifact.status} and cannot be exhibited")
        for other in self.repo.list("exhibitions"):
            if other.id == exclude:
                continue
            if artifact_id in other.artifact_ids and ranges_overlap(
                    start, end, other.start_date, other.end_date):
                raise ConflictError(
                    f"artifact {artifact_id} is already in {other.name!r} "
                    "during that period")

    def get_exhibition(self, exhibition_id):
        return self.repo.get("exhibitions", exhibition_id)

    def list_exhibitions(self, active_on=None):
        exhibitions = self.repo.list("exhibitions")
        if active_on:
            day = parse_date(active_on, "active_on")
            exhibitions = [e for e in exhibitions
                           if parse_date(e.start_date) <= day <= parse_date(e.end_date)]
        return sorted(exhibitions, key=lambda e: (e.start_date, e.name))

    def add_artifact(self, exhibition_id, artifact_id):
        exhibition = self.get_exhibition(exhibition_id)
        if artifact_id in exhibition.artifact_ids:
            raise ConflictError("artifact is already in this exhibition")
        self._check_artifact_free(
            artifact_id, exhibition.start_date, exhibition.end_date,
            exclude=exhibition.id)
        exhibition.artifact_ids.append(artifact_id)
        return exhibition

    def remove_artifact(self, exhibition_id, artifact_id):
        exhibition = self.get_exhibition(exhibition_id)
        if artifact_id not in exhibition.artifact_ids:
            raise ValidationError("artifact is not in this exhibition")
        exhibition.artifact_ids.remove(artifact_id)
        return exhibition

    def exhibitions_for_artifact(self, artifact_id):
        self.catalog.get_artifact(artifact_id)
        return [e for e in self.list_exhibitions() if artifact_id in e.artifact_ids]

    def duration_days(self, exhibition_id):
        exhibition = self.get_exhibition(exhibition_id)
        return (parse_date(exhibition.end_date) - parse_date(exhibition.start_date)).days + 1

    def is_open_on(self, exhibition_id, day):
        exhibition = self.get_exhibition(exhibition_id)
        moment = parse_date(day)
        return parse_date(exhibition.start_date) <= moment <= parse_date(exhibition.end_date)

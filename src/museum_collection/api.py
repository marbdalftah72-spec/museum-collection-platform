"""MuseumPlatform facade plus a transport-agnostic dispatch layer.

The dispatch method mirrors a REST-style API (method + path + payload
in, ``{"status": ..., "data": ...}`` out) so it can sit behind any web
framework, a CLI, or tests without change.
"""
from .analytics import AnalyticsService
from .catalog import CatalogService
from .conservation import ConservationService
from .errors import MuseumError, NotFoundError, ValidationError
from .exhibitions import ExhibitionService
from .loans import LoanService
from .provenance import ProvenanceService
from .reporting import ReportingService
from .repository import Repository
from .storage import load_repository, save_repository
from .ticketing import TicketingService


class MuseumPlatform:
    def __init__(self, repository=None):
        self.repo = repository or Repository()
        self.catalog = CatalogService(self.repo)
        self.exhibitions = ExhibitionService(self.repo, self.catalog)
        self.loans = LoanService(self.repo, self.catalog)
        self.conservation = ConservationService(self.repo, self.catalog)
        self.provenance = ProvenanceService(self.repo, self.catalog)
        self.ticketing = TicketingService(self.repo, self.catalog, self.exhibitions)
        self.reporting = ReportingService(
            self.repo, self.catalog, self.exhibitions, self.loans,
            self.conservation, self.ticketing)
        self.analytics = AnalyticsService(self.repo, self.catalog)

    # -- construction / persistence ----------------------------------
    @classmethod
    def with_seed_data(cls):
        from .seed import seed_platform
        return seed_platform(cls())

    def save(self, path):
        return save_repository(self.repo, path)

    @classmethod
    def load(cls, path):
        return cls(load_repository(path))

    def snapshot(self):
        return self.repo.to_dict()

    # -- convenience pass-throughs -----------------------------------
    def stats(self):
        return self.reporting.summary()

    def search_artifacts(self, **filters):
        return self.catalog.search_artifacts(**filters)

    def add_artifact(self, **fields):
        return self.catalog.add_artifact(**fields)

    def book_tickets(self, **fields):
        return self.ticketing.book_tickets(**fields)

    def health(self):
        return {"status": "ok", "counts": self.repo.counts()}

    # -- dispatch -----------------------------------------------------
    def dispatch(self, method, path, payload=None):
        payload = dict(payload or {})
        method = str(method).upper()
        parts = [part for part in str(path).split("/") if part]
        try:
            status, data = self._route(method, parts, payload)
        except MuseumError as exc:
            return {"status": exc.status_code, "error": str(exc)}
        except (TypeError, ValueError) as exc:
            return {"status": 422, "error": str(exc)}
        return {"status": status, "data": data}

    def _route(self, method, parts, payload):
        if parts == ["health"] and method == "GET":
            return 200, self.health()
        if parts == ["stats"] and method == "GET":
            return 200, self.stats()
        if parts == ["report"] and method == "GET":
            return 200, {"report": self.reporting.text_report()}
        if parts == ["analytics"] and method == "GET":
            return 200, {
                "decades": self.analytics.decade_histogram(),
                "average_value_cents": self.analytics.average_value_cents(),
                "artist_ranking": self.analytics.artist_ranking(),
                "tag_cloud": self.analytics.tag_cloud(),
            }
        if parts == ["artifacts"] and method == "GET":
            filters = {k: payload[k] for k in
                       ("query", "category", "artist_id", "gallery_id",
                        "condition", "status", "tag", "sort_by") if k in payload}
            return 200, [a.to_dict() for a in self.search_artifacts(**filters)]
        if parts == ["artifacts"] and method == "POST":
            return 201, self.catalog.add_artifact(**payload).to_dict()
        if len(parts) == 2 and parts[0] == "artifacts" and method == "GET":
            return 200, self.catalog.get_artifact(parts[1]).to_dict()
        if len(parts) == 2 and parts[0] == "artifacts" and method == "PATCH":
            return 200, self.catalog.update_artifact(parts[1], **payload).to_dict()
        if len(parts) == 2 and parts[0] == "artifacts" and method == "DELETE":
            return 200, self.catalog.remove_artifact(parts[1]).to_dict()
        if len(parts) == 3 and parts[0] == "artifacts" and parts[2] == "provenance":
            if method == "GET":
                return 200, [e.to_dict() for e in self.provenance.history(parts[1])]
            if method == "POST":
                return 201, self.provenance.add_event(parts[1], **payload).to_dict()
        if parts == ["artists"] and method == "GET":
            return 200, [a.to_dict() for a in self.catalog.list_artists()]
        if parts == ["artists"] and method == "POST":
            return 201, self.catalog.add_artist(**payload).to_dict()
        if parts == ["galleries"] and method == "GET":
            return 200, [g.to_dict() for g in self.catalog.list_galleries()]
        if parts == ["galleries"] and method == "POST":
            return 201, self.catalog.add_gallery(**payload).to_dict()
        if parts == ["exhibitions"] and method == "GET":
            return 200, [e.to_dict() for e in
                         self.exhibitions.list_exhibitions(payload.get("active_on"))]
        if parts == ["exhibitions"] and method == "POST":
            return 201, self.exhibitions.create_exhibition(**payload).to_dict()
        if len(parts) == 2 and parts[0] == "exhibitions" and method == "GET":
            return 200, self.exhibitions.get_exhibition(parts[1]).to_dict()
        if parts == ["loans"] and method == "GET":
            return 200, [loan.to_dict() for loan in self.loans.list_loans(
                status=payload.get("status"), artifact_id=payload.get("artifact_id"))]
        if parts == ["loans"] and method == "POST":
            return 201, self.loans.create_loan(**payload).to_dict()
        if len(parts) == 3 and parts[0] == "loans" and method == "POST":
            actions = {"activate": self.loans.activate_loan,
                       "return": lambda loan_id: self.loans.return_loan(
                           loan_id, payload.get("returned_date")),
                       "cancel": self.loans.cancel_loan}
            if parts[2] in actions:
                return 200, actions[parts[2]](parts[1]).to_dict()
        if parts == ["conservation"] and method == "GET":
            return 200, [r.to_dict() for r in self.conservation.list_records(
                artifact_id=payload.get("artifact_id"), status=payload.get("status"))]
        if parts == ["conservation"] and method == "POST":
            return 201, self.conservation.schedule(**payload).to_dict()
        if parts == ["tickets"] and method == "POST":
            return 201, self.ticketing.book_tickets(**payload).to_dict()
        if parts == ["tickets"] and method == "GET":
            return 200, [b.to_dict() for b in self.ticketing.list_bookings(
                exhibition_id=payload.get("exhibition_id"),
                status=payload.get("status"))]
        if len(parts) == 3 and parts[0] == "tickets" and method == "POST":
            if parts[2] == "cancel":
                return 200, self.ticketing.cancel_booking(parts[1]).to_dict()
            if parts[2] == "check-in":
                return 200, self.ticketing.check_in(parts[1]).to_dict()
        if parts == ["memberships"] and method == "POST":
            return 201, self.ticketing.create_membership(**payload).to_dict()
        if parts == ["donations"] and method == "POST":
            return 201, self.ticketing.record_donation(**payload).to_dict()
        if parts == ["donations"] and method == "GET":
            return 200, [d.to_dict() for d in
                         self.ticketing.list_donations(payload.get("purpose"))]
        if method not in ("GET", "POST", "PATCH", "DELETE"):
            raise ValidationError(f"unsupported method: {method}")
        raise NotFoundError(f"no route for {method} /{'/'.join(parts)}")

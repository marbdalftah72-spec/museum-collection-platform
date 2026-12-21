"""Provenance: chronological ownership and location history."""
from .errors import ConflictError
from .models import ProvenanceEvent
from .utils import parse_date
from .validation import optional_text, require_text, validate_provenance_type


class ProvenanceService:
    def __init__(self, repo, catalog):
        self.repo = repo
        self.catalog = catalog

    def add_event(self, artifact_id, event_date, owner, event_type="Transferred",
                  location="", notes="", event_id=None, allow_out_of_order=False):
        self.catalog.get_artifact(artifact_id)
        moment = parse_date(event_date, "date")
        existing = self.history(artifact_id)
        if existing and not allow_out_of_order:
            latest = parse_date(existing[-1].date)
            if moment < latest:
                raise ConflictError(
                    "provenance events must be chronological; latest is "
                    f"{existing[-1].date}")
        event = ProvenanceEvent(
            id=event_id or self.repo.next_id("provenance"),
            artifact_id=artifact_id, date=moment.isoformat(),
            owner=require_text(owner, "owner"),
            event_type=validate_provenance_type(event_type),
            location=optional_text(location, "location", 200),
            notes=optional_text(notes, "notes"),
        )
        return self.repo.add("provenance", event)

    def history(self, artifact_id):
        self.catalog.get_artifact(artifact_id)
        events = [e for e in self.repo.list("provenance")
                  if e.artifact_id == artifact_id]
        return sorted(events, key=lambda e: (e.date, e.id))

    def current_owner(self, artifact_id):
        events = self.history(artifact_id)
        return events[-1].owner if events else ""

    def owners(self, artifact_id):
        seen, out = set(), []
        for event in self.history(artifact_id):
            if event.owner not in seen:
                seen.add(event.owner)
                out.append(event.owner)
        return out

    def validate_chain(self, artifact_id):
        events = self.history(artifact_id)
        problems = []
        for previous, current in zip(events, events[1:]):
            if parse_date(current.date) < parse_date(previous.date):
                problems.append(f"{current.id} predates {previous.id}")
            if current.owner == previous.owner and current.event_type == "Transferred":
                problems.append(f"{current.id} transfers to the same owner")
        return {"artifact_id": artifact_id, "events": len(events),
                "valid": not problems, "problems": problems}

    def artifacts_owned_by(self, owner):
        wanted = owner.strip().lower()
        ids = []
        for artifact in self.catalog.list_artifacts():
            if self.current_owner(artifact.id).lower() == wanted:
                ids.append(artifact.id)
        return ids

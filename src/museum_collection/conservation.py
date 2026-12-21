"""Conservation treatments and condition care."""
from .constants import CONDITIONS
from .errors import ValidationError
from .models import ConservationRecord
from .utils import parse_date
from .validation import (
    optional_text, require_choice, require_int, require_text,
    validate_date_range,
)


class ConservationService:
    def __init__(self, repo, catalog):
        self.repo = repo
        self.catalog = catalog

    def schedule(self, artifact_id, conservator, treatment, start_date,
                 end_date="", cost_cents=0, notes="", record_id=None):
        self.catalog.get_artifact(artifact_id)
        start = parse_date(start_date, "start_date")
        end_iso = ""
        if end_date:
            _, end = validate_date_range(start, end_date)
            end_iso = end.isoformat()
        record = ConservationRecord(
            id=record_id or self.repo.next_id("conservation"),
            artifact_id=artifact_id,
            conservator=require_text(conservator, "conservator"),
            treatment=require_text(treatment, "treatment"),
            start_date=start.isoformat(), end_date=end_iso,
            cost_cents=require_int(cost_cents, "cost_cents", 0),
            status="Planned", notes=optional_text(notes, "notes"),
        )
        return self.repo.add("conservation", record)

    def get_record(self, record_id):
        return self.repo.get("conservation", record_id)

    def list_records(self, artifact_id=None, status=None):
        records = self.repo.list("conservation")
        if artifact_id:
            records = [r for r in records if r.artifact_id == artifact_id]
        if status:
            records = [r for r in records if r.status == status]
        return sorted(records, key=lambda r: (r.start_date, r.id))

    def start(self, record_id):
        record = self.get_record(record_id)
        if record.status != "Planned":
            raise ValidationError(f"only Planned work can start, not {record.status}")
        record.status = "InProgress"
        self.catalog.get_artifact(record.artifact_id).status = "InConservation"
        return record

    def complete(self, record_id, end_date, new_condition=None, final_cost_cents=None):
        record = self.get_record(record_id)
        if record.status not in ("Planned", "InProgress"):
            raise ValidationError(f"work in status {record.status} cannot complete")
        _, end = validate_date_range(record.start_date, end_date)
        record.end_date = end.isoformat()
        record.status = "Completed"
        if final_cost_cents is not None:
            record.cost_cents = require_int(final_cost_cents, "final_cost_cents", 0)
        artifact = self.catalog.get_artifact(record.artifact_id)
        if artifact.status == "InConservation":
            artifact.status = "InStorage"
        if new_condition:
            artifact.condition = require_choice(new_condition, "new_condition", CONDITIONS)
        return record

    def cancel(self, record_id):
        record = self.get_record(record_id)
        if record.status == "Completed":
            raise ValidationError("completed work cannot be cancelled")
        record.status = "Cancelled"
        artifact = self.catalog.get_artifact(record.artifact_id)
        if artifact.status == "InConservation":
            artifact.status = "InStorage"
        return record

    def needs_attention(self):
        """Artifacts in Poor or Fragile condition with no open treatment."""
        busy = {r.artifact_id for r in self.repo.list("conservation")
                if r.status in ("Planned", "InProgress")}
        return [a for a in self.catalog.list_artifacts()
                if a.condition in ("Poor", "Fragile") and a.id not in busy
                and a.status != "Retired"]

    def total_cost_cents(self, status=None):
        return sum(r.cost_cents for r in self.list_records(status=status))

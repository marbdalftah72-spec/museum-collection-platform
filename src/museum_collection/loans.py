"""Outgoing artifact loans."""
from datetime import date

from .errors import ConflictError, ValidationError
from .models import Loan
from .utils import parse_date, ranges_overlap
from .validation import require_int, require_text, validate_date_range

OPEN_STATUSES = ("Approved", "Active", "Overdue")


class LoanService:
    def __init__(self, repo, catalog):
        self.repo = repo
        self.catalog = catalog

    def create_loan(self, artifact_id, borrower, start_date, end_date,
                    insurance_cents=0, loan_id=None):
        artifact = self.catalog.get_artifact(artifact_id)
        if artifact.status == "Retired":
            raise ConflictError("retired artifacts cannot be loaned")
        start, end = validate_date_range(start_date, end_date)
        for other in self.repo.list("loans"):
            if (other.artifact_id == artifact_id
                    and other.status in OPEN_STATUSES
                    and ranges_overlap(start, end, other.start_date, other.end_date)):
                raise ConflictError(
                    f"artifact already has an open loan {other.id} "
                    f"from {other.start_date} to {other.end_date}")
        loan = Loan(
            id=loan_id or self.repo.next_id("loans"),
            artifact_id=artifact_id,
            borrower=require_text(borrower, "borrower"),
            start_date=start.isoformat(), end_date=end.isoformat(),
            insurance_cents=require_int(insurance_cents, "insurance_cents", 0),
            status="Approved",
        )
        return self.repo.add("loans", loan)

    def get_loan(self, loan_id):
        return self.repo.get("loans", loan_id)

    def list_loans(self, status=None, artifact_id=None):
        loans = self.repo.list("loans")
        if status:
            loans = [loan for loan in loans if loan.status == status]
        if artifact_id:
            loans = [loan for loan in loans if loan.artifact_id == artifact_id]
        return sorted(loans, key=lambda loan: (loan.start_date, loan.id))

    def activate_loan(self, loan_id):
        loan = self.get_loan(loan_id)
        if loan.status != "Approved":
            raise ValidationError(f"only Approved loans can activate, not {loan.status}")
        loan.status = "Active"
        self.catalog.get_artifact(loan.artifact_id).status = "OnLoan"
        return loan

    def return_loan(self, loan_id, returned_date=None):
        loan = self.get_loan(loan_id)
        if loan.status not in ("Active", "Overdue", "Approved"):
            raise ValidationError(f"loan in status {loan.status} cannot be returned")
        loan.status = "Returned"
        loan.returned_date = parse_date(returned_date or date.today()).isoformat()
        artifact = self.catalog.get_artifact(loan.artifact_id)
        if artifact.status == "OnLoan":
            artifact.status = "InStorage"
        return loan

    def cancel_loan(self, loan_id):
        loan = self.get_loan(loan_id)
        if loan.status == "Returned":
            raise ValidationError("returned loans cannot be cancelled")
        loan.status = "Cancelled"
        return loan

    def refresh_overdue(self, today=None):
        moment = parse_date(today or date.today(), "today")
        changed = []
        for loan in self.repo.list("loans"):
            if loan.status == "Active" and parse_date(loan.end_date) < moment:
                loan.status = "Overdue"
                changed.append(loan)
        return changed

    def overdue_loans(self, today=None):
        self.refresh_overdue(today)
        return self.list_loans(status="Overdue")

    def total_insured_cents(self):
        return sum(loan.insurance_cents for loan in self.repo.list("loans")
                   if loan.status in OPEN_STATUSES)

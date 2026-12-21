"""Summaries, breakdowns and CSV / text reports."""
import csv
import io
from collections import Counter, defaultdict

from .utils import format_money


class ReportingService:
    def __init__(self, repo, catalog, exhibitions, loans, conservation, ticketing):
        self.repo = repo
        self.catalog = catalog
        self.exhibitions = exhibitions
        self.loans = loans
        self.conservation = conservation
        self.ticketing = ticketing

    def summary(self):
        artifacts = self.catalog.list_artifacts()
        return {
            "counts": self.repo.counts(),
            "total_artifacts": len(artifacts),
            "total_value_cents": sum(a.value_cents for a in artifacts),
            "on_display": sum(1 for a in artifacts if a.status == "OnDisplay"),
            "in_storage": sum(1 for a in artifacts if a.status == "InStorage"),
            "on_loan": sum(1 for a in artifacts if a.status == "OnLoan"),
            "needs_conservation_attention": len(self.conservation.needs_attention()),
            "ticket_revenue_cents": self.ticketing.ticket_revenue_cents(),
            "donation_total_cents": self.ticketing.donation_total_cents(),
            "conservation_cost_cents": self.conservation.total_cost_cents(),
            "insured_loan_value_cents": self.loans.total_insured_cents(),
        }

    def value_by_category(self):
        totals = defaultdict(int)
        counts = Counter()
        for artifact in self.catalog.list_artifacts():
            totals[artifact.category] += artifact.value_cents
            counts[artifact.category] += 1
        return {key: {"count": counts[key], "value_cents": totals[key]}
                for key in sorted(totals)}

    def value_by_gallery(self):
        totals = defaultdict(int)
        for artifact in self.catalog.list_artifacts():
            totals[artifact.gallery_id or "(storage)"] += artifact.value_cents
        return dict(sorted(totals.items()))

    def condition_breakdown(self):
        return dict(sorted(Counter(
            a.condition for a in self.catalog.list_artifacts()).items()))

    def status_breakdown(self):
        return dict(sorted(Counter(
            a.status for a in self.catalog.list_artifacts()).items()))

    def exhibition_report(self):
        rows = []
        for exhibition in self.exhibitions.list_exhibitions():
            bookings = [b for b in self.ticketing.list_bookings(exhibition.id)
                        if b.status != "Cancelled"]
            rows.append({
                "id": exhibition.id, "name": exhibition.name,
                "start_date": exhibition.start_date, "end_date": exhibition.end_date,
                "artifacts": len(exhibition.artifact_ids),
                "tickets_sold": sum(b.quantity for b in bookings),
                "revenue_cents": sum(b.total_cents for b in bookings),
            })
        return rows

    def donations_by_purpose(self):
        totals = defaultdict(int)
        for donation in self.ticketing.list_donations():
            totals[donation.purpose] += donation.amount_cents
        return dict(sorted(totals.items()))

    def artifacts_csv(self):
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["id", "accession_number", "title", "category", "medium",
                         "year_created", "artist_id", "gallery_id", "condition",
                         "status", "value_cents", "tags"])
        for a in self.catalog.list_artifacts():
            writer.writerow([a.id, a.accession_number, a.title, a.category,
                             a.medium, a.year_created, a.artist_id, a.gallery_id,
                             a.condition, a.status, a.value_cents,
                             ";".join(a.tags)])
        return buffer.getvalue()

    def exhibitions_csv(self):
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(["id", "name", "start_date", "end_date", "artifacts",
                         "tickets_sold", "revenue_cents"])
        for row in self.exhibition_report():
            writer.writerow([row["id"], row["name"], row["start_date"],
                             row["end_date"], row["artifacts"],
                             row["tickets_sold"], row["revenue_cents"]])
        return buffer.getvalue()

    def text_report(self):
        data = self.summary()
        lines = [
            "Museum Collection Report",
            "=" * 28,
            f"Artifacts: {data['total_artifacts']}",
            f"Collection value: {format_money(data['total_value_cents'])}",
            f"On display: {data['on_display']}  In storage: {data['in_storage']}"
            f"  On loan: {data['on_loan']}",
            f"Needs conservation attention: "
            f"{data['needs_conservation_attention']}",
            f"Ticket revenue: {format_money(data['ticket_revenue_cents'])}",
            f"Donations: {format_money(data['donation_total_cents'])}",
            "",
            "Value by category:",
        ]
        for category, row in self.value_by_category().items():
            lines.append(f"  {category}: {row['count']} items, "
                         f"{format_money(row['value_cents'])}")
        lines.append("")
        lines.append("Exhibitions:")
        for row in self.exhibition_report():
            lines.append(f"  {row['name']} ({row['start_date']} to "
                         f"{row['end_date']}): {row['tickets_sold']} tickets, "
                         f"{format_money(row['revenue_cents'])}")
        return "\n".join(lines) + "\n"

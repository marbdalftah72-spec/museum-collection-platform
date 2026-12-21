import unittest

from museum_collection import MuseumPlatform
from museum_collection.errors import CapacityError, ConflictError, ValidationError


class TicketingTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()
        self.ticketing = self.platform.ticketing
        self.exhibition = self.platform.exhibitions.list_exhibitions()[0]

    def test_seed_revenue_and_capacity(self):
        self.assertEqual(self.ticketing.ticket_revenue_cents(), 6750)
        self.assertEqual(
            self.ticketing.remaining_capacity(self.exhibition.id, "2026-06-01"), 115)

    def test_booking_and_discount(self):
        membership = self.ticketing.create_membership(
            "New Member", "member@example.org", "Individual",
            start_date="2026-01-01")
        quote = self.ticketing.quote(self.exhibition.id, 2, membership.id, "2026-06-02")
        self.assertEqual(quote["gross_cents"], 3000)
        self.assertEqual(quote["discount_cents"], 300)
        booking = self.ticketing.book_tickets(
            self.exhibition.id, "New Member", "2026-06-02", quantity=2,
            membership_id=membership.id)
        self.assertEqual(booking.total_cents, 2700)

    def test_booking_outside_exhibition_dates(self):
        with self.assertRaises(ValidationError):
            self.ticketing.book_tickets(
                self.exhibition.id, "Early Bird", "2026-01-01", quantity=1)

    def test_capacity_enforced(self):
        gallery = self.platform.catalog.get_gallery(self.exhibition.gallery_id)
        gallery.capacity = 6  # 5 already booked on 2026-06-01
        with self.assertRaises(CapacityError):
            self.ticketing.book_tickets(
                self.exhibition.id, "Group", "2026-06-01", quantity=2)

    def test_cancel_frees_capacity_and_check_in(self):
        booking = self.ticketing.book_tickets(
            self.exhibition.id, "Visitor", "2026-06-03", quantity=4)
        self.ticketing.check_in(booking.id)
        self.assertEqual(booking.status, "CheckedIn")
        other = self.ticketing.book_tickets(
            self.exhibition.id, "Visitor Two", "2026-06-03", quantity=4)
        self.ticketing.cancel_booking(other.id)
        self.assertEqual(self.ticketing.booked_on(self.exhibition.id, "2026-06-03"), 4)
        with self.assertRaises(ValidationError):
            self.ticketing.cancel_booking(other.id)

    def test_membership_rules(self):
        with self.assertRaises(ValidationError):
            self.ticketing.create_membership("X", "bad-email", "Individual")
        with self.assertRaises(ValidationError):
            self.ticketing.create_membership("X", "x@example.org", "Gold")
        with self.assertRaises(ConflictError):
            self.ticketing.create_membership(
                "Grace Again", "grace@example.org", "Family",
                start_date="2026-06-01")

    def test_membership_renewal_and_expiry(self):
        membership = self.ticketing.create_membership(
            "Renewer", "renew@example.org", "Family", start_date="2025-01-01")
        self.assertFalse(self.ticketing.is_active(membership, "2026-06-01"))
        self.ticketing.renew_membership(membership.id)
        self.assertTrue(self.ticketing.is_active(membership, "2026-06-01"))

    def test_donations(self):
        self.assertEqual(self.ticketing.donation_total_cents(), 7500000)
        self.assertEqual(
            self.ticketing.donation_total_cents("Conservation"), 5000000)
        self.assertEqual(self.ticketing.public_donor_names(),
                         ["Marlow Family Trust"])
        with self.assertRaises(ValidationError):
            self.ticketing.record_donation("X", 0)
        with self.assertRaises(ValidationError):
            self.ticketing.record_donation("X", 100, purpose="Nope")


class ReportingAnalyticsTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()
        self.reporting = self.platform.reporting
        self.analytics = self.platform.analytics

    def test_summary(self):
        summary = self.reporting.summary()
        self.assertEqual(summary["total_artifacts"], 12)
        self.assertEqual(summary["total_value_cents"], 406700000)
        self.assertEqual(summary["on_display"], 9)
        self.assertEqual(summary["in_storage"], 3)

    def test_breakdowns(self):
        by_category = self.reporting.value_by_category()
        self.assertEqual(by_category["Painting"]["count"], 2)
        self.assertEqual(by_category["Sculpture"]["value_cents"], 116000000)
        self.assertEqual(self.reporting.condition_breakdown()["Fragile"], 2)
        self.assertEqual(self.reporting.status_breakdown()["OnDisplay"], 9)
        self.assertEqual(
            self.reporting.donations_by_purpose()["Acquisitions"], 2500000)

    def test_exhibition_report(self):
        rows = self.reporting.exhibition_report()
        self.assertEqual(rows[0]["name"], "Rivers and Cities")
        self.assertEqual(rows[0]["tickets_sold"], 5)
        self.assertEqual(rows[0]["revenue_cents"], 6750)

    def test_csv_exports(self):
        artifacts_csv = self.reporting.artifacts_csv()
        self.assertTrue(artifacts_csv.startswith("id,accession_number,title"))
        self.assertEqual(len(artifacts_csv.strip().splitlines()), 13)
        self.assertIn("River at Dawn", artifacts_csv)
        exhibitions_csv = self.reporting.exhibitions_csv()
        self.assertEqual(len(exhibitions_csv.strip().splitlines()), 3)

    def test_text_report(self):
        report = self.reporting.text_report()
        self.assertIn("Museum Collection Report", report)
        self.assertIn("USD 4,067,000.00", report)
        self.assertIn("Rivers and Cities", report)

    def test_analytics_extremes(self):
        self.assertEqual(self.analytics.oldest(1)[0].title, "Stone Boundary Marker")
        self.assertEqual(self.analytics.newest(1)[0].title, "Reclining Form")
        self.assertEqual(self.analytics.most_valuable(1)[0].title, "Illuminated Atlas")
        self.assertGreater(self.analytics.average_value_cents(), 0)
        self.assertGreater(self.analytics.median_value_cents(), 0)
        self.assertGreater(self.analytics.average_age_years(2026), 100)

    def test_analytics_histograms_and_rankings(self):
        decades = self.analytics.decade_histogram()
        self.assertEqual(sum(decades.values()), 12)
        self.assertEqual(decades["1860"], 1)
        ranking = self.analytics.artist_ranking()
        self.assertEqual(ranking[0]["artifacts"], 4)  # Unknown Maker
        tags = {row["tag"]: row["count"] for row in self.analytics.tag_cloud()}
        self.assertEqual(tags["river"], 2)
        utilisation = self.analytics.gallery_utilisation()
        self.assertEqual(len(utilisation), 3)

    def test_insurance_gap(self):
        # Seed loan is fully insured, so no gap.
        self.assertEqual(self.analytics.insurance_gap(), [])
        artifact = self.platform.search_artifacts(query="harbour")[0]
        self.platform.loans.create_loan(
            artifact.id, "Underinsured Museum", "2027-01-01", "2027-02-01",
            insurance_cents=100)
        gaps = self.analytics.insurance_gap()
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["artifact_id"], artifact.id)


if __name__ == "__main__":
    unittest.main()

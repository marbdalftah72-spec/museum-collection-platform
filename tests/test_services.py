import unittest

from museum_collection import MuseumPlatform
from museum_collection.errors import ConflictError, ValidationError


class ExhibitionTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()
        self.exhibitions = self.platform.exhibitions

    def test_gallery_conflict(self):
        north = self.platform.catalog.list_galleries()[0]
        with self.assertRaises(ConflictError):
            self.exhibitions.create_exhibition(
                "Clash", north.id, "2026-06-01", "2026-06-30")

    def test_artifact_double_booking(self):
        archive = [g for g in self.platform.catalog.list_galleries()
                   if g.name == "Archive Room"][0]
        river = self.platform.search_artifacts(query="river at dawn")[0]
        with self.assertRaises(ConflictError):
            self.exhibitions.create_exhibition(
                "Clash", archive.id, "2026-06-01", "2026-06-30",
                artifact_ids=[river.id])

    def test_create_and_membership_of_artifacts(self):
        archive = [g for g in self.platform.catalog.list_galleries()
                   if g.name == "Archive Room"][0]
        exhibition = self.exhibitions.create_exhibition(
            "Maps", archive.id, "2027-01-01", "2027-03-01",
            ticket_price_cents=900)
        atlas = self.platform.search_artifacts(query="atlas")[0]
        self.exhibitions.add_artifact(exhibition.id, atlas.id)
        self.assertIn(atlas.id, exhibition.artifact_ids)
        with self.assertRaises(ConflictError):
            self.exhibitions.add_artifact(exhibition.id, atlas.id)
        self.exhibitions.remove_artifact(exhibition.id, atlas.id)
        self.assertNotIn(atlas.id, exhibition.artifact_ids)
        with self.assertRaises(ValidationError):
            self.exhibitions.remove_artifact(exhibition.id, atlas.id)

    def test_dates_and_open_check(self):
        exhibition = self.exhibitions.list_exhibitions()[0]
        self.assertTrue(self.exhibitions.is_open_on(exhibition.id, "2026-06-15"))
        self.assertFalse(self.exhibitions.is_open_on(exhibition.id, "2027-06-15"))
        self.assertGreater(self.exhibitions.duration_days(exhibition.id), 100)
        self.assertEqual(len(self.exhibitions.list_exhibitions(active_on="2026-07-01")), 2)
        with self.assertRaises(ValidationError):
            self.exhibitions.create_exhibition(
                "Backwards", exhibition.gallery_id, "2028-02-01", "2028-01-01")


class LoanTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()
        self.loans = self.platform.loans
        self.artifact = self.platform.search_artifacts(query="harbour")[0]

    def test_loan_lifecycle(self):
        loan = self.loans.create_loan(self.artifact.id, "Other Museum",
                                      "2027-01-01", "2027-03-01",
                                      insurance_cents=1000)
        self.loans.activate_loan(loan.id)
        self.assertEqual(
            self.platform.catalog.get_artifact(self.artifact.id).status, "OnLoan")
        self.loans.return_loan(loan.id, "2027-02-15")
        self.assertEqual(loan.status, "Returned")
        self.assertEqual(
            self.platform.catalog.get_artifact(self.artifact.id).status, "InStorage")

    def test_overlapping_loan_rejected(self):
        self.loans.create_loan(self.artifact.id, "A", "2027-01-01", "2027-03-01")
        with self.assertRaises(ConflictError):
            self.loans.create_loan(self.artifact.id, "B", "2027-02-01", "2027-04-01")
        # A later, non-overlapping loan is fine.
        self.loans.create_loan(self.artifact.id, "B", "2027-03-02", "2027-04-01")

    def test_overdue_sweep(self):
        loan = self.loans.create_loan(self.artifact.id, "A",
                                      "2026-01-01", "2026-02-01")
        self.loans.activate_loan(loan.id)
        changed = self.loans.refresh_overdue("2026-03-01")
        self.assertEqual([item.id for item in changed], [loan.id])
        self.assertEqual(len(self.loans.overdue_loans("2026-03-01")), 1)

    def test_cancel_and_insurance_total(self):
        loan = self.loans.create_loan(self.artifact.id, "A", "2027-01-01",
                                      "2027-02-01", insurance_cents=500)
        self.assertGreaterEqual(self.loans.total_insured_cents(), 500)
        self.loans.cancel_loan(loan.id)
        with self.assertRaises(ValidationError):
            self.loans.activate_loan(loan.id)


class ConservationTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()
        self.conservation = self.platform.conservation

    def test_attention_list_excludes_scheduled(self):
        titles = [a.title for a in self.conservation.needs_attention()]
        # Night Tram and Illuminated Atlas are Fragile with no treatment;
        # the Poor cedar chest already has scheduled work.
        self.assertIn("Night Tram", titles)
        self.assertIn("Illuminated Atlas", titles)
        self.assertNotIn("Carved Cedar Chest", titles)

    def test_treatment_lifecycle(self):
        tram = self.platform.search_artifacts(query="night tram")[0]
        record = self.conservation.schedule(
            tram.id, "Mina Park", "Rehouse and flatten",
            "2026-04-01", cost_cents=40000)
        self.conservation.start(record.id)
        self.assertEqual(
            self.platform.catalog.get_artifact(tram.id).status, "InConservation")
        self.conservation.complete(record.id, "2026-04-20",
                                   new_condition="Good", final_cost_cents=45000)
        artifact = self.platform.catalog.get_artifact(tram.id)
        self.assertEqual(artifact.condition, "Good")
        self.assertEqual(artifact.status, "InStorage")
        self.assertEqual(record.cost_cents, 45000)
        with self.assertRaises(ValidationError):
            self.conservation.cancel(record.id)

    def test_cost_totals(self):
        self.assertEqual(self.conservation.total_cost_cents(status="Planned"), 180000)


class ProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()
        self.provenance = self.platform.provenance
        self.river = self.platform.search_artifacts(query="river at dawn")[0]

    def test_history_and_owner(self):
        history = self.provenance.history(self.river.id)
        self.assertEqual(len(history), 3)
        self.assertEqual(self.provenance.current_owner(self.river.id), "City Museum")
        self.assertEqual(self.provenance.owners(self.river.id),
                         ["Ada Marlow", "Marlow Family Trust", "City Museum"])

    def test_chronology_enforced(self):
        with self.assertRaises(ConflictError):
            self.provenance.add_event(self.river.id, "1900-01-01", "Someone")
        event = self.provenance.add_event(
            self.river.id, "1900-01-01", "Someone", allow_out_of_order=True)
        self.assertIsNotNone(event.id)

    def test_chain_validation(self):
        result = self.provenance.validate_chain(self.river.id)
        self.assertTrue(result["valid"])
        self.assertEqual(result["events"], 3)
        self.assertIn(self.river.id,
                      self.provenance.artifacts_owned_by("city museum"))


if __name__ == "__main__":
    unittest.main()

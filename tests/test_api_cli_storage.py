import contextlib
import io
import json
import os
import tempfile
import unittest

from museum_collection import MuseumPlatform
from museum_collection.cli import main
from museum_collection.errors import ValidationError


class StorageTest(unittest.TestCase):
    def test_round_trip(self):
        platform = MuseumPlatform.with_seed_data()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "museum.json")
            platform.save(path)
            restored = MuseumPlatform.load(path)
            self.assertEqual(restored.stats()["total_artifacts"], 12)
            self.assertEqual(restored.snapshot(), platform.snapshot())
            # New ids continue without colliding with restored ones.
            artifact = restored.add_artifact(
                title="Later Work", category="Print", medium="Etching",
                year_created=2020)
            self.assertNotIn(artifact.id,
                             [a.id for a in platform.catalog.list_artifacts()])

    def test_load_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValidationError):
                MuseumPlatform.load(os.path.join(tmp, "missing.json"))
            bad = os.path.join(tmp, "bad.json")
            with open(bad, "w", encoding="utf-8") as handle:
                handle.write("{not json")
            with self.assertRaises(ValidationError):
                MuseumPlatform.load(bad)
            wrong = os.path.join(tmp, "wrong.json")
            with open(wrong, "w", encoding="utf-8") as handle:
                json.dump({"schema_version": 99, "collections": {}}, handle)
            with self.assertRaises(ValidationError):
                MuseumPlatform.load(wrong)


class DispatchTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()

    def test_health_and_stats(self):
        self.assertEqual(self.platform.dispatch("GET", "/health")["status"], 200)
        stats = self.platform.dispatch("GET", "/stats")
        self.assertEqual(stats["data"]["total_artifacts"], 12)

    def test_artifact_crud_via_dispatch(self):
        created = self.platform.dispatch("POST", "/artifacts", {
            "title": "Dispatch Print", "category": "Print",
            "medium": "Etching", "year_created": 2001})
        self.assertEqual(created["status"], 201)
        artifact_id = created["data"]["id"]
        fetched = self.platform.dispatch("GET", f"/artifacts/{artifact_id}")
        self.assertEqual(fetched["data"]["title"], "Dispatch Print")
        patched = self.platform.dispatch(
            "PATCH", f"/artifacts/{artifact_id}", {"condition": "Excellent"})
        self.assertEqual(patched["data"]["condition"], "Excellent")
        deleted = self.platform.dispatch("DELETE", f"/artifacts/{artifact_id}")
        self.assertEqual(deleted["status"], 200)
        self.assertEqual(
            self.platform.dispatch("GET", f"/artifacts/{artifact_id}")["status"], 404)

    def test_search_via_dispatch(self):
        response = self.platform.dispatch(
            "GET", "/artifacts", {"category": "Sculpture"})
        self.assertEqual(len(response["data"]), 2)

    def test_ticket_and_membership_via_dispatch(self):
        membership = self.platform.dispatch("POST", "/memberships", {
            "member_name": "Dispatch Member", "email": "d@example.org",
            "tier": "Patron", "start_date": "2026-01-01"})
        self.assertEqual(membership["status"], 201)
        booking = self.platform.dispatch("POST", "/tickets", {
            "exhibition_id": "exh-0001", "visitor_name": "Dispatch Member",
            "visit_date": "2026-06-10", "quantity": 2,
            "membership_id": membership["data"]["id"]})
        self.assertEqual(booking["status"], 201)
        self.assertEqual(booking["data"]["total_cents"], 2250)
        cancelled = self.platform.dispatch(
            "POST", f"/tickets/{booking['data']['id']}/cancel")
        self.assertEqual(cancelled["data"]["status"], "Cancelled")

    def test_provenance_via_dispatch(self):
        river = self.platform.search_artifacts(query="river at dawn")[0]
        history = self.platform.dispatch("GET", f"/artifacts/{river.id}/provenance")
        self.assertEqual(len(history["data"]), 3)
        added = self.platform.dispatch("POST", f"/artifacts/{river.id}/provenance", {
            "event_date": "2026-01-01", "owner": "City Museum",
            "event_type": "Exhibited"})
        self.assertEqual(added["status"], 201)

    def test_error_mapping(self):
        self.assertEqual(self.platform.dispatch("GET", "/nope")["status"], 404)
        invalid = self.platform.dispatch("POST", "/artifacts", {"title": "X"})
        self.assertEqual(invalid["status"], 422)
        self.assertIn("error", invalid)
        conflict = self.platform.dispatch("POST", "/memberships", {
            "member_name": "Grace", "email": "grace@example.org",
            "tier": "Family", "start_date": "2026-06-01"})
        self.assertEqual(conflict["status"], 409)

    def test_loan_actions_via_dispatch(self):
        artifact = self.platform.search_artifacts(query="harbour")[0]
        loan = self.platform.dispatch("POST", "/loans", {
            "artifact_id": artifact.id, "borrower": "Elsewhere",
            "start_date": "2027-01-01", "end_date": "2027-02-01"})
        self.assertEqual(loan["status"], 201)
        activated = self.platform.dispatch(
            "POST", f"/loans/{loan['data']['id']}/activate")
        self.assertEqual(activated["data"]["status"], "Active")
        returned = self.platform.dispatch(
            "POST", f"/loans/{loan['data']['id']}/return",
            {"returned_date": "2027-01-20"})
        self.assertEqual(returned["data"]["status"], "Returned")


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_demo_and_stats(self):
        code, out = self.run_cli(["demo"])
        self.assertEqual(code, 0)
        self.assertIn("Museum Collection Platform", out)
        code, out = self.run_cli(["stats"])
        self.assertEqual(json.loads(out)["total_artifacts"], 12)

    def test_search_and_listings(self):
        code, out = self.run_cli(["search", "--query", "river"])
        self.assertIn("River at Dawn", out)
        code, out = self.run_cli(["exhibitions"])
        self.assertIn("Rivers and Cities", out)
        code, out = self.run_cli(["list-artifacts", "--category", "Painting"])
        self.assertIn("Harbour Fog", out)
        self.assertNotIn("Standing Figure", out)

    def test_export_csv(self):
        code, out = self.run_cli(["export", "--format", "csv"])
        self.assertTrue(out.startswith("id,accession_number"))
        code, out = self.run_cli(["export", "--format", "json"])
        self.assertIn("artifacts", json.loads(out))

    def test_seed_add_and_book_with_data_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "museum.json")
            code, _ = self.run_cli(["seed", "--out", path])
            self.assertEqual(code, 0)
            code, out = self.run_cli([
                "--data", path, "add-artifact", "--title", "CLI Print",
                "--category", "Print", "--medium", "Woodcut", "--year", "2024",
                "--tags", "river,print"])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["title"], "CLI Print")
            code, out = self.run_cli([
                "--data", path, "book", "--exhibition-id", "exh-0001",
                "--visitor", "CLI Visitor", "--date", "2026-06-05",
                "--quantity", "2"])
            self.assertEqual(json.loads(out)["total_cents"], 3000)
            restored = MuseumPlatform.load(path)
            self.assertEqual(restored.stats()["total_artifacts"], 13)

    def test_cli_error_exit_code(self):
        buffer = io.StringIO()
        with contextlib.redirect_stderr(buffer):
            code = main(["show", "art-9999"])
        self.assertEqual(code, 1)
        self.assertIn("error", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()

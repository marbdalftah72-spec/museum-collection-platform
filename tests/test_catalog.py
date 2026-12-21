import unittest

from museum_collection import MuseumPlatform
from museum_collection.errors import ConflictError, NotFoundError, ValidationError
from museum_collection.utils import format_money, parse_date, ranges_overlap, slugify
from museum_collection.validation import validate_email


class UtilsTest(unittest.TestCase):
    def test_format_money(self):
        self.assertEqual(format_money(123456), "USD 1,234.56")
        self.assertEqual(format_money(-50), "-USD 0.50")
        self.assertEqual(format_money(0), "USD 0.00")

    def test_parse_date_rejects_garbage(self):
        with self.assertRaises(ValidationError):
            parse_date("not-a-date")
        with self.assertRaises(ValidationError):
            parse_date("")

    def test_ranges_overlap_inclusive(self):
        self.assertTrue(ranges_overlap("2026-01-01", "2026-01-10",
                                       "2026-01-10", "2026-01-20"))
        self.assertFalse(ranges_overlap("2026-01-01", "2026-01-09",
                                        "2026-01-10", "2026-01-20"))

    def test_slugify_and_email(self):
        self.assertEqual(slugify("River at Dawn!"), "river-at-dawn")
        self.assertEqual(validate_email("Ada@Example.org"), "ada@example.org")
        with self.assertRaises(ValidationError):
            validate_email("nope")


class CatalogTest(unittest.TestCase):
    def setUp(self):
        self.platform = MuseumPlatform.with_seed_data()
        self.catalog = self.platform.catalog

    def test_seed_counts(self):
        counts = self.platform.repo.counts()
        self.assertEqual(counts["artifacts"], 12)
        self.assertEqual(counts["artists"], 5)
        self.assertEqual(counts["galleries"], 3)
        self.assertEqual(counts["exhibitions"], 2)

    def test_search_by_query(self):
        titles = [a.title for a in self.platform.search_artifacts(query="river")]
        self.assertEqual(titles, ["River at Dawn", "Woven River Tapestry"])

    def test_search_by_artist_name(self):
        results = self.platform.search_artifacts(query="kenji")
        self.assertEqual(len(results), 2)

    def test_search_filters(self):
        self.assertEqual(len(self.platform.search_artifacts(category="Painting")), 2)
        self.assertEqual(len(self.platform.search_artifacts(tag="bronze")), 2)
        self.assertEqual(len(self.platform.search_artifacts(status="InStorage")), 3)
        self.assertEqual(len(self.platform.search_artifacts(condition="Fragile")), 2)
        self.assertEqual(
            len(self.platform.search_artifacts(year_from=1900, year_to=1999)), 4)
        self.assertEqual(
            len(self.platform.search_artifacts(min_value_cents=50000000)), 3)

    def test_search_sorting(self):
        by_value = self.platform.search_artifacts(sort_by="value")
        self.assertEqual(by_value[0].title, "Illuminated Atlas")
        by_year = self.platform.search_artifacts(sort_by="year")
        self.assertEqual(by_year[0].title, "Stone Boundary Marker")
        with self.assertRaises(ValidationError):
            self.platform.search_artifacts(sort_by="bogus")

    def test_add_artifact_validation(self):
        with self.assertRaises(ValidationError):
            self.catalog.add_artifact("X", "Nope", "Oil", 1900)
        with self.assertRaises(ValidationError):
            self.catalog.add_artifact("", "Painting", "Oil", 1900)
        with self.assertRaises(ValidationError):
            self.catalog.add_artifact("X", "Painting", "Oil", 99999)
        with self.assertRaises(ValidationError):
            self.catalog.add_artifact("X", "Painting", "Oil", 1900, value_cents=-1)
        with self.assertRaises(NotFoundError):
            self.catalog.add_artifact("X", "Painting", "Oil", 1900, artist_id="artist-9999")

    def test_duplicate_accession_rejected(self):
        with self.assertRaises(ConflictError):
            self.catalog.add_artifact("Copy", "Painting", "Oil", 1900,
                                      accession_number="1962.0001")
        with self.assertRaises(ValidationError):
            self.catalog.add_artifact("Copy", "Painting", "Oil", 1900,
                                      accession_number="bad-format")

    def test_add_and_update_artifact(self):
        artifact = self.catalog.add_artifact(
            "New Print", "Print", "Woodcut", 2024, tags=["River", "river", "Print"])
        self.assertEqual(artifact.tags, ["river", "print"])
        updated = self.catalog.update_artifact(artifact.id, condition="Excellent",
                                               value_cents=5000)
        self.assertEqual(updated.condition, "Excellent")
        self.assertEqual(updated.value_cents, 5000)
        with self.assertRaises(ValidationError):
            self.catalog.update_artifact(artifact.id, accession_number="2000.0001")

    def test_artist_validation_and_lookup(self):
        with self.assertRaises(ValidationError):
            self.catalog.add_artist("Time Traveller", 1900, 1850)
        artist = self.catalog.find_artist_by_name("ada marlow")
        self.assertIsNotNone(artist)
        self.assertEqual(len(self.catalog.artifacts_by_artist(artist.id)), 2)
        self.assertIsNone(self.catalog.find_artist_by_name("Nobody"))

    def test_gallery_validation_and_contents(self):
        with self.assertRaises(ValidationError):
            self.catalog.add_gallery("Tiny", capacity=0)
        north = self.catalog.list_galleries()[0]
        self.assertTrue(self.catalog.artifacts_in_gallery(north.id))

    def test_move_and_retire(self):
        artifact = self.platform.search_artifacts(query="night tram")[0]
        gallery = self.catalog.list_galleries()[0]
        moved = self.catalog.move_artifact(artifact.id, gallery.id)
        self.assertEqual(moved.status, "OnDisplay")
        retired = self.catalog.retire_artifact(artifact.id)
        self.assertEqual(retired.status, "Retired")
        self.assertEqual(retired.gallery_id, "")

    def test_missing_artifact(self):
        with self.assertRaises(NotFoundError):
            self.catalog.get_artifact("art-9999")


if __name__ == "__main__":
    unittest.main()

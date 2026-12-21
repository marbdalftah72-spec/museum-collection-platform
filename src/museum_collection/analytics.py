"""Collection analytics: ages, decades, artists, extremes."""
import statistics
from collections import Counter, defaultdict
from datetime import date


class AnalyticsService:
    def __init__(self, repo, catalog):
        self.repo = repo
        self.catalog = catalog

    def _artifacts(self):
        return self.catalog.list_artifacts()

    def oldest(self, limit=5):
        return sorted(self._artifacts(),
                      key=lambda a: (a.year_created, a.title))[:limit]

    def newest(self, limit=5):
        return sorted(self._artifacts(),
                      key=lambda a: (-a.year_created, a.title))[:limit]

    def most_valuable(self, limit=5):
        return sorted(self._artifacts(),
                      key=lambda a: (-a.value_cents, a.title))[:limit]

    def average_value_cents(self):
        artifacts = self._artifacts()
        if not artifacts:
            return 0
        return round(statistics.fmean(a.value_cents for a in artifacts))

    def median_value_cents(self):
        artifacts = self._artifacts()
        if not artifacts:
            return 0
        return int(statistics.median(a.value_cents for a in artifacts))

    def average_age_years(self, reference_year=None):
        artifacts = self._artifacts()
        if not artifacts:
            return 0.0
        year = reference_year or date.today().year
        return round(statistics.fmean(year - a.year_created for a in artifacts), 2)

    def decade_histogram(self):
        counts = Counter()
        for artifact in self._artifacts():
            decade = (artifact.year_created // 10) * 10
            counts[decade] += 1
        return {str(decade): counts[decade] for decade in sorted(counts)}

    def century_histogram(self):
        counts = Counter()
        for artifact in self._artifacts():
            century = ((artifact.year_created - 1) // 100) + 1 \
                if artifact.year_created > 0 else artifact.year_created // 100
            counts[century] += 1
        return {str(c): counts[c] for c in sorted(counts)}

    def artist_ranking(self, limit=10):
        counts = Counter(a.artist_id for a in self._artifacts() if a.artist_id)
        values = defaultdict(int)
        for artifact in self._artifacts():
            if artifact.artist_id:
                values[artifact.artist_id] += artifact.value_cents
        rows = []
        for artist_id, count in counts.most_common(limit):
            artist = self.repo.get("artists", artist_id, required=False)
            rows.append({
                "artist_id": artist_id,
                "name": artist.name if artist else artist_id,
                "artifacts": count,
                "value_cents": values[artist_id],
            })
        return rows

    def tag_cloud(self, limit=20):
        counts = Counter()
        for artifact in self._artifacts():
            counts.update(artifact.tags)
        return [{"tag": tag, "count": count}
                for tag, count in counts.most_common(limit)]

    def gallery_utilisation(self):
        rows = []
        for gallery in self.catalog.list_galleries():
            placed = len(self.catalog.artifacts_in_gallery(gallery.id))
            rows.append({
                "gallery_id": gallery.id, "name": gallery.name,
                "artifacts": placed, "capacity": gallery.capacity,
                "utilisation_percent": round(100 * placed / gallery.capacity, 2)
                if gallery.capacity else 0.0,
            })
        return rows

    def insurance_gap(self):
        """Artifacts whose value exceeds any open loan insurance cover."""
        cover = {}
        for loan in self.repo.list("loans"):
            if loan.status in ("Approved", "Active", "Overdue"):
                cover[loan.artifact_id] = max(
                    cover.get(loan.artifact_id, 0), loan.insurance_cents)
        gaps = []
        for artifact_id, insured in sorted(cover.items()):
            artifact = self.catalog.get_artifact(artifact_id)
            if insured < artifact.value_cents:
                gaps.append({"artifact_id": artifact_id,
                             "value_cents": artifact.value_cents,
                             "insured_cents": insured,
                             "gap_cents": artifact.value_cents - insured})
        return gaps

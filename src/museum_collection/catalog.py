"""Catalogue service: artists, galleries and artifacts."""
from .errors import ConflictError, ValidationError
from .models import Artist, Artifact, Gallery
from .utils import clean_tags, normalize_text
from .validation import (
    optional_text, require_int, require_text, validate_artist_fields,
    validate_artifact_fields,
)


class CatalogService:
    def __init__(self, repo):
        self.repo = repo

    # -- artists -----------------------------------------------------
    def add_artist(self, name, birth_year=None, death_year=None,
                   nationality="", biography="", artist_id=None):
        data = validate_artist_fields({
            "name": name, "birth_year": birth_year, "death_year": death_year,
            "nationality": nationality, "biography": biography,
        })
        artist = Artist(id=artist_id or self.repo.next_id("artists"), **data)
        return self.repo.add("artists", artist)

    def get_artist(self, artist_id):
        return self.repo.get("artists", artist_id)

    def list_artists(self):
        return sorted(self.repo.list("artists"), key=lambda a: normalize_text(a.name))

    def find_artist_by_name(self, name):
        wanted = normalize_text(name)
        for artist in self.repo.list("artists"):
            if normalize_text(artist.name) == wanted:
                return artist
        return None

    def artifacts_by_artist(self, artist_id):
        self.get_artist(artist_id)
        return [a for a in self.repo.list("artifacts") if a.artist_id == artist_id]

    # -- galleries ---------------------------------------------------
    def add_gallery(self, name, floor=1, capacity=100, theme="",
                    climate_controlled=False, gallery_id=None):
        gallery = Gallery(
            id=gallery_id or self.repo.next_id("galleries"),
            name=require_text(name, "name"),
            floor=require_int(floor, "floor", -5, 100),
            capacity=require_int(capacity, "capacity", 1, 100000),
            theme=optional_text(theme, "theme", 200),
            climate_controlled=bool(climate_controlled),
        )
        return self.repo.add("galleries", gallery)

    def get_gallery(self, gallery_id):
        return self.repo.get("galleries", gallery_id)

    def list_galleries(self):
        return sorted(self.repo.list("galleries"), key=lambda g: (g.floor, g.name))

    def artifacts_in_gallery(self, gallery_id):
        self.get_gallery(gallery_id)
        return [a for a in self.repo.list("artifacts") if a.gallery_id == gallery_id]

    # -- artifacts ---------------------------------------------------
    def add_artifact(self, title, category, medium, year_created,
                     artist_id="", gallery_id="", accession_number="",
                     value_cents=0, weight_kg=0.0, condition="Good",
                     status="InStorage", description="", tags=None,
                     artifact_id=None):
        data = validate_artifact_fields({
            "title": title, "category": category, "medium": medium,
            "year_created": year_created, "value_cents": value_cents,
            "weight_kg": weight_kg, "condition": condition, "status": status,
            "description": description, "tags": tags or [],
            "accession_number": accession_number,
        })
        if artist_id:
            self.get_artist(artist_id)
        if gallery_id:
            self.get_gallery(gallery_id)
        if accession_number:
            for existing in self.repo.list("artifacts"):
                if existing.accession_number == accession_number:
                    raise ConflictError(
                        f"accession number already used: {accession_number}")
        artifact = Artifact(
            id=artifact_id or self.repo.next_id("artifacts"),
            artist_id=artist_id or "", gallery_id=gallery_id or "",
            tags=clean_tags(data.pop("tags")),
            **{k: v for k, v in data.items() if k != "tags"},
        )
        return self.repo.add("artifacts", artifact)

    def get_artifact(self, artifact_id):
        return self.repo.get("artifacts", artifact_id)

    def list_artifacts(self):
        return self.repo.list("artifacts")

    def update_artifact(self, artifact_id, **changes):
        artifact = self.get_artifact(artifact_id)
        allowed = {"title", "category", "medium", "year_created", "value_cents",
                   "weight_kg", "condition", "status", "description", "tags",
                   "gallery_id", "artist_id"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValidationError(f"cannot update fields: {', '.join(sorted(unknown))}")
        merged = artifact.to_dict()
        merged.update(changes)
        validated = validate_artifact_fields(merged)
        if changes.get("gallery_id"):
            self.get_gallery(changes["gallery_id"])
        if changes.get("artist_id"):
            self.get_artist(changes["artist_id"])
        for key in allowed:
            if key in changes:
                setattr(artifact, key,
                        clean_tags(changes[key]) if key == "tags" else validated[key])
        return artifact

    def move_artifact(self, artifact_id, gallery_id):
        artifact = self.get_artifact(artifact_id)
        if gallery_id:
            self.get_gallery(gallery_id)
        artifact.gallery_id = gallery_id or ""
        if gallery_id and artifact.status == "InStorage":
            artifact.status = "OnDisplay"
        return artifact

    def retire_artifact(self, artifact_id):
        artifact = self.get_artifact(artifact_id)
        artifact.status = "Retired"
        artifact.gallery_id = ""
        return artifact

    def remove_artifact(self, artifact_id):
        return self.repo.remove("artifacts", artifact_id)

    def search_artifacts(self, query="", category=None, artist_id=None,
                         gallery_id=None, condition=None, status=None,
                         tag=None, year_from=None, year_to=None,
                         min_value_cents=None, sort_by="title"):
        wanted = normalize_text(query)
        results = []
        for artifact in self.repo.list("artifacts"):
            if category and artifact.category != category:
                continue
            if artist_id and artifact.artist_id != artist_id:
                continue
            if gallery_id and artifact.gallery_id != gallery_id:
                continue
            if condition and artifact.condition != condition:
                continue
            if status and artifact.status != status:
                continue
            if tag and normalize_text(tag) not in artifact.tags:
                continue
            if year_from is not None and artifact.year_created < year_from:
                continue
            if year_to is not None and artifact.year_created > year_to:
                continue
            if min_value_cents is not None and artifact.value_cents < min_value_cents:
                continue
            if wanted:
                artist = self.repo.get("artists", artifact.artist_id, required=False)
                haystack = normalize_text(" ".join([
                    artifact.title, artifact.medium, artifact.description,
                    artifact.category, " ".join(artifact.tags),
                    artist.name if artist else "",
                ]))
                if wanted not in haystack:
                    continue
            results.append(artifact)
        sorters = {
            "title": lambda a: normalize_text(a.title),
            "year": lambda a: (a.year_created, a.title),
            "value": lambda a: (-a.value_cents, a.title),
            "newest": lambda a: (-a.year_created, a.title),
        }
        if sort_by not in sorters:
            raise ValidationError(f"sort_by must be one of: {', '.join(sorters)}")
        return sorted(results, key=sorters[sort_by])

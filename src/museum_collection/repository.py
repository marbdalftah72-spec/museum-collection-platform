"""In-memory repository holding every collection."""
from .constants import COLLECTIONS
from .errors import ConflictError, NotFoundError
from .models import MODEL_TYPES
from .utils import IdGenerator

PREFIXES = {
    "artists": "artist", "galleries": "gal", "artifacts": "art",
    "exhibitions": "exh", "loans": "loan", "conservation": "cons",
    "provenance": "prov", "memberships": "mem", "bookings": "book",
    "donations": "don",
}


class Repository:
    def __init__(self):
        self.data = {name: {} for name in COLLECTIONS}
        self.ids = IdGenerator()

    def _check(self, collection):
        if collection not in self.data:
            raise NotFoundError(f"unknown collection: {collection}")

    def next_id(self, collection):
        self._check(collection)
        while True:
            candidate = self.ids.next(PREFIXES[collection])
            if candidate not in self.data[collection]:
                return candidate

    def add(self, collection, record):
        self._check(collection)
        if record.id in self.data[collection]:
            raise ConflictError(f"{collection[:-1]} already exists: {record.id}")
        self.data[collection][record.id] = record
        self.ids.observe(record.id)
        return record

    def get(self, collection, record_id, required=True):
        self._check(collection)
        record = self.data[collection].get(str(record_id))
        if record is None and required:
            raise NotFoundError(f"{collection[:-1]} not found: {record_id}")
        return record

    def list(self, collection):
        self._check(collection)
        return [self.data[collection][key] for key in sorted(self.data[collection])]

    def remove(self, collection, record_id):
        record = self.get(collection, record_id)
        del self.data[collection][record.id]
        return record

    def count(self, collection):
        self._check(collection)
        return len(self.data[collection])

    def counts(self):
        return {name: len(self.data[name]) for name in COLLECTIONS}

    def to_dict(self):
        return {
            name: [record.to_dict() for record in self.list(name)]
            for name in COLLECTIONS
        }

    @classmethod
    def from_dict(cls, payload):
        repo = cls()
        for name in COLLECTIONS:
            model = MODEL_TYPES[name]
            for item in payload.get(name, []):
                repo.add(name, model.from_dict(item))
        return repo

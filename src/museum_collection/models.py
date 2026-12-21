"""Dataclass domain models with dict round-tripping."""
from dataclasses import asdict, dataclass, field


class _Model:
    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        known = {f for f in cls.__dataclass_fields__}  # type: ignore[attr-defined]
        return cls(**{k: v for k, v in dict(data).items() if k in known})


@dataclass
class Artist(_Model):
    id: str
    name: str
    birth_year: object = None
    death_year: object = None
    nationality: str = ""
    biography: str = ""


@dataclass
class Gallery(_Model):
    id: str
    name: str
    floor: int = 1
    capacity: int = 100
    theme: str = ""
    climate_controlled: bool = False


@dataclass
class Artifact(_Model):
    id: str
    title: str
    category: str
    medium: str
    year_created: int
    artist_id: str = ""
    gallery_id: str = ""
    accession_number: str = ""
    value_cents: int = 0
    weight_kg: float = 0.0
    condition: str = "Good"
    status: str = "InStorage"
    description: str = ""
    tags: list = field(default_factory=list)


@dataclass
class Exhibition(_Model):
    id: str
    name: str
    gallery_id: str
    start_date: str
    end_date: str
    curator: str = ""
    description: str = ""
    ticket_price_cents: int = 0
    artifact_ids: list = field(default_factory=list)


@dataclass
class Loan(_Model):
    id: str
    artifact_id: str
    borrower: str
    start_date: str
    end_date: str
    insurance_cents: int = 0
    status: str = "Approved"
    returned_date: str = ""


@dataclass
class ConservationRecord(_Model):
    id: str
    artifact_id: str
    conservator: str
    treatment: str
    start_date: str
    end_date: str = ""
    cost_cents: int = 0
    status: str = "Planned"
    notes: str = ""


@dataclass
class ProvenanceEvent(_Model):
    id: str
    artifact_id: str
    date: str
    owner: str
    event_type: str = "Transferred"
    location: str = ""
    notes: str = ""


@dataclass
class Membership(_Model):
    id: str
    member_name: str
    email: str
    tier: str
    start_date: str
    end_date: str
    price_cents: int = 0


@dataclass
class TicketBooking(_Model):
    id: str
    exhibition_id: str
    visitor_name: str
    visit_date: str
    quantity: int = 1
    total_cents: int = 0
    discount_cents: int = 0
    status: str = "Confirmed"
    membership_id: str = ""


@dataclass
class Donation(_Model):
    id: str
    donor_name: str
    amount_cents: int
    date: str
    purpose: str = "General"
    anonymous: bool = False


MODEL_TYPES = {
    "artists": Artist, "galleries": Gallery, "artifacts": Artifact,
    "exhibitions": Exhibition, "loans": Loan,
    "conservation": ConservationRecord, "provenance": ProvenanceEvent,
    "memberships": Membership, "bookings": TicketBooking,
    "donations": Donation,
}

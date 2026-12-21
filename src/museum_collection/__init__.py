"""Museum Collection Platform — public API."""
from .api import MuseumPlatform
from .errors import (
    CapacityError, ConflictError, MuseumError, NotFoundError, ValidationError,
)
from .models import (
    Artist, Artifact, ConservationRecord, Donation, Exhibition, Gallery,
    Loan, Membership, ProvenanceEvent, TicketBooking,
)

__version__ = "1.0.0"
__all__ = [
    "MuseumPlatform", "MuseumError", "ValidationError", "NotFoundError",
    "ConflictError", "CapacityError", "Artist", "Artifact", "Gallery",
    "Exhibition", "Loan", "ConservationRecord", "ProvenanceEvent",
    "Membership", "TicketBooking", "Donation", "__version__",
]

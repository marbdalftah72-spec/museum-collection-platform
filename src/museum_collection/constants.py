"""Shared vocabularies and limits."""

CATEGORIES = (
    "Painting", "Sculpture", "Photograph", "Textile", "Ceramic",
    "Metalwork", "Manuscript", "Furniture", "Jewellery", "Instrument",
    "Archaeology", "Print",
)
CONDITIONS = ("Excellent", "Good", "Fair", "Poor", "Fragile")
ARTIFACT_STATUSES = ("OnDisplay", "InStorage", "OnLoan", "InConservation", "Retired")
LOAN_STATUSES = ("Approved", "Active", "Returned", "Overdue", "Cancelled")
CONSERVATION_STATUSES = ("Planned", "InProgress", "Completed", "Cancelled")
PROVENANCE_TYPES = ("Created", "Acquired", "Transferred", "Exhibited", "Restored", "Donated", "Purchased")
MEMBERSHIP_TIERS = {
    "Individual": {"price_cents": 6000, "discount_percent": 10},
    "Family": {"price_cents": 11000, "discount_percent": 15},
    "Patron": {"price_cents": 50000, "discount_percent": 25},
    "Lifetime": {"price_cents": 250000, "discount_percent": 100},
}
BOOKING_STATUSES = ("Confirmed", "Cancelled", "CheckedIn")
DONATION_PURPOSES = ("General", "Acquisitions", "Conservation", "Education", "Building")
SCHEMA_VERSION = 1
MAX_TAGS_PER_ARTIFACT = 20
MAX_TICKETS_PER_BOOKING = 50
MIN_YEAR = -3000
MAX_YEAR = 2100
COLLECTIONS = (
    "artists", "galleries", "artifacts", "exhibitions", "loans",
    "conservation", "provenance", "memberships", "bookings", "donations",
)

# Architecture

## Layers

1. **Models** (`models.py`) — plain dataclasses, no behaviour beyond
   dict round-tripping. Ten record types: Artist, Gallery, Artifact,
   Exhibition, Loan, ConservationRecord, ProvenanceEvent, Membership,
   TicketBooking, Donation.
2. **Repository** (`repository.py`) — one in-memory dict per
   collection, deterministic sequential ids, duplicate protection.
3. **Services** — one per subsystem, each owning its invariants:
   - `catalog.py` — artists, galleries, artifacts, search.
   - `exhibitions.py` — gallery date conflicts, artifact double-booking.
   - `loans.py` — overlap protection, activation/return, overdue sweep.
   - `conservation.py` — treatment lifecycle, condition updates,
     attention list.
   - `provenance.py` — chronological chain, current owner, validation.
   - `ticketing.py` — memberships, capacity-aware bookings, donations.
   - `reporting.py` — summaries, breakdowns, CSV and text reports.
   - `analytics.py` — decades, value statistics, rankings, utilisation.
4. **Facade** (`api.py`) — `MuseumPlatform` wires the services together
   and exposes `dispatch(method, path, payload)`, a REST-shaped,
   transport-agnostic API.
5. **CLI** (`cli.py`) — argparse front end over the same facade.
6. **Persistence** (`storage.py`) — atomic JSON save (temp file +
   rename) with a schema version; load validates the document shape.

## Invariants enforced in services

- Accession numbers are unique and shaped `YYYY.NNNN`.
- A gallery hosts at most one exhibition at a time; an artifact is in
  at most one overlapping exhibition.
- Artifacts that are on loan, retired or in conservation cannot be
  exhibited; retired artifacts cannot be loaned.
- Open loans for one artifact never overlap.
- Provenance events are chronological unless explicitly overridden.
- Ticket bookings respect gallery capacity per day and membership
  discount rules; cancelled bookings free capacity.
- Money is integer cents everywhere; percentages round half-up.

## Errors

All domain failures raise subclasses of `MuseumError` carrying an
HTTP-style `status_code`: `ValidationError` (422), `NotFoundError`
(404), `ConflictError` / `CapacityError` (409). The dispatch layer
converts them into `{"status": ..., "error": ...}` responses.

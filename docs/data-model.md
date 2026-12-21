# Data model

All records are dataclasses serialised to JSON. Money fields end in
`_cents` and are integers. Dates are ISO `YYYY-MM-DD` strings.

## Artist
`id, name, birth_year, death_year, nationality, biography`

## Gallery
`id, name, floor, capacity, theme, climate_controlled`
Capacity is the per-day ticket ceiling for exhibitions in the gallery.

## Artifact
`id, title, category, medium, year_created, artist_id, gallery_id,
accession_number, value_cents, weight_kg, condition, status,
description, tags`

Categories: Painting, Sculpture, Photograph, Textile, Ceramic,
Metalwork, Manuscript, Furniture, Jewellery, Instrument, Archaeology,
Print. Conditions: Excellent, Good, Fair, Poor, Fragile. Statuses:
OnDisplay, InStorage, OnLoan, InConservation, Retired.

## Exhibition
`id, name, gallery_id, start_date, end_date, curator, description,
ticket_price_cents, artifact_ids`

## Loan
`id, artifact_id, borrower, start_date, end_date, insurance_cents,
status, returned_date` — statuses Approved, Active, Returned, Overdue,
Cancelled.

## ConservationRecord
`id, artifact_id, conservator, treatment, start_date, end_date,
cost_cents, status, notes` — Planned, InProgress, Completed, Cancelled.

## ProvenanceEvent
`id, artifact_id, date, owner, event_type, location, notes` — Created,
Acquired, Transferred, Exhibited, Restored, Donated, Purchased.

## Membership
`id, member_name, email, tier, start_date, end_date, price_cents`
Tiers: Individual (10% discount), Family (15%), Patron (25%),
Lifetime (100%, 100-year term).

## TicketBooking
`id, exhibition_id, visitor_name, visit_date, quantity, total_cents,
discount_cents, status, membership_id` — Confirmed, Cancelled,
CheckedIn.

## Donation
`id, donor_name, amount_cents, date, purpose, anonymous`
Purposes: General, Acquisitions, Conservation, Education, Building.

## Saved file format

```json
{
  "schema_version": 1,
  "id_counters": {"art": 12, "exh": 2},
  "collections": {"artists": [...], "artifacts": [...], "...": []}
}
```

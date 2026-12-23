# Operations guide

This guide maps everyday museum workflows to the modules that already
implement them. It adds documentation only; behaviour is unchanged.

| Workflow | Entry point | Module |
|---|---|---|
| Catalogue artifacts, artists and galleries | `MuseumPlatform.search_artifacts`, CLI `search` / `list-artifacts` | `catalog.py` |
| Schedule exhibitions without gallery or date conflicts | CLI `exhibitions` | `exhibitions.py` |
| Track outgoing loans, insurance values and overdue returns | service layer | `loans.py` |
| Schedule conservation treatments and update condition | service layer | `conservation.py` |
| Record chronological provenance per artifact | dispatch `/artifacts/<id>/provenance` | `provenance.py` |
| Sell capacity-aware tickets; memberships and donations | `MuseumPlatform.book_tickets` | `ticketing.py` |
| Reports, CSV export and collection analytics | CLI `report` / `export`, dispatch `/report` / `/analytics` | `reporting.py`, `analytics.py` |
| Save and reload the whole collection | `MuseumPlatform.save` / `load` | `storage.py` |

## Verified seed-data snapshot

Running the demo against the deterministic seed data reports 12 artifacts
(9 on display, 3 in storage), 2 items needing conservation attention and
a collection value of USD 4,067,000.00. These figures describe the bundled
sample data only.

## Checks before publishing a change

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
PYTHONPATH=src python3 examples/collection_walkthrough.py
PYTHONPATH=src python3 -m museum_collection demo
```

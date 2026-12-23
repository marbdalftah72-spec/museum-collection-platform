# Museum Collection Platform

Author: Ammar — AI Engineer

A runnable, dependency-free Python platform for museum
collection workflows: cataloguing artifacts and artists, organising
galleries and exhibitions, tracking loans, conservation work and
provenance, selling exhibition tickets, managing memberships and
donations, and producing reports and analytics.

Built with the Python standard library only. No installation of third
party packages is required.

## Highlights

- **Catalogue** — artifacts, artists, galleries, accession numbers,
  categories, media, tags, condition and status tracking, full-text-ish
  search, filtering and sorting.
- **Exhibitions** — date and gallery conflict detection, artifact
  assignment, capacity-aware ticketing.
- **Loans** — outgoing loans with overlap protection, insurance values,
  return workflow and overdue detection.
- **Conservation** — treatment scheduling, cost tracking, completion
  updating artifact condition.
- **Provenance** — chronological ownership / location history per
  artifact with chain validation.
- **Memberships & donations** — tiers, discounts, renewal, expiry,
  donation totals by purpose.
- **Reporting & analytics** — collection value by category and gallery,
  condition breakdown, decade histogram, CSV export, revenue reports.
- **Persistence** — whole-platform JSON save / load with round-trip
  fidelity.
- **Interfaces** — a programmatic API facade with an action-dispatch
  layer (API-like, transport agnostic) and a full command line
  interface.

## Quick start

```bash
cd project63-museum-collection-platform
PYTHONPATH=src python3 -m museum_collection demo
PYTHONPATH=src python3 -m museum_collection stats
PYTHONPATH=src python3 -m museum_collection search --query river
PYTHONPATH=src python3 -m museum_collection list-artifacts --category Painting
PYTHONPATH=src python3 -m museum_collection exhibitions
PYTHONPATH=src python3 -m museum_collection report
PYTHONPATH=src python3 -m museum_collection export --format csv
```

## Using the API

```python
from museum_collection import MuseumPlatform

platform = MuseumPlatform.with_seed_data()
print(platform.stats())
results = platform.search_artifacts(query="bronze")
booking = platform.book_tickets(
    exhibition_id="exh-001", visitor_name="Ada Lovelace",
    visit_date="2026-06-01", quantity=2,
)
platform.save("museum.json")
restored = MuseumPlatform.load("museum.json")
```

The dispatch layer mirrors a REST-style API without any web framework:

```python
response = platform.dispatch("GET", "/artifacts", {"category": "Sculpture"})
response = platform.dispatch("POST", "/tickets", {
    "exhibition_id": "exh-001", "visitor_name": "Grace Hopper",
    "visit_date": "2026-06-02", "quantity": 3,
})
# response == {"status": 201, "data": {...}}
```

## Running tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Project layout

```
src/museum_collection/
  __init__.py        public exports
  __main__.py        python -m entry point
  errors.py          exception hierarchy
  constants.py       categories, statuses, tiers, limits
  utils.py           dates, money, slugs, overlap helpers
  validation.py      field and cross-field validation
  models.py          dataclass domain models
  repository.py      in-memory collections
  storage.py         JSON persistence
  catalog.py         artifact / artist / gallery service
  exhibitions.py     exhibition scheduling service
  loans.py           loan service
  conservation.py    conservation service
  provenance.py      provenance service
  ticketing.py       tickets, memberships, donations
  reporting.py       summaries and CSV export
  analytics.py       collection analytics
  seed.py            deterministic sample data
  api.py             MuseumPlatform facade + dispatch
  cli.py             argparse command line interface
docs/                architecture, API, CLI and data-model guides
examples/            runnable example script
tests/               unittest suite (50+ tests)
```

## Design notes

- Money is always integer cents; dates are ISO `YYYY-MM-DD` strings at
  the boundary and `datetime.date` objects inside services.
- Every mutation goes through validation; services raise typed errors
  (`ValidationError`, `NotFoundError`, `ConflictError`) instead of
  returning sentinel values.
- Persistence is a single JSON document with a schema version, so a
  collection can be version-controlled or moved between machines.

## License

MIT — see `LICENSE`.

---

## 🖼️ Project Snapshot

![Museum Collection Platform cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Museum%20Collection&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Museum Collection Platform repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=museum-collection-platform&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [💼 LinkedIn](https://www.linkedin.com/in/ammar-abdelfttah-4279b0325/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)

---

## Logo, architecture and operations

<p align="center">
  <img src="assets/logo.svg" alt="Museum Collection Platform logo" width="180">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-stdlib%20only-3776AB?logo=python&logoColor=white">
  <img alt="CLI" src="https://img.shields.io/badge/Interface-CLI%20%2B%20API-203a43?logo=gnubash&logoColor=white">
  <img alt="Storage" src="https://img.shields.io/badge/Storage-JSON-c9a227?logo=json&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/Tests-unittest-2c5364?logo=python&logoColor=white">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-0f2027">
</p>

![Museum Collection Platform architecture](assets/architecture.svg)

- Visual assets are documented in [`docs/VISUAL_ASSETS.md`](docs/VISUAL_ASSETS.md).
- Day-to-day workflows are mapped to modules in [`docs/OPERATIONS_GUIDE.md`](docs/OPERATIONS_GUIDE.md).
- A runnable public-API walkthrough lives in [`examples/collection_walkthrough.py`](examples/collection_walkthrough.py), covered by `tests/test_collection_walkthrough.py`.
- Contribution and security notes: [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md).

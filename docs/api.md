# API guide

## Programmatic API

```python
from museum_collection import MuseumPlatform

platform = MuseumPlatform.with_seed_data()   # or MuseumPlatform()
platform.stats()
platform.search_artifacts(query="bronze", category="Sculpture")
platform.catalog.add_artist("New Artist", 1900, 1970)
platform.exhibitions.create_exhibition(...)
platform.loans.create_loan(...)
platform.conservation.schedule(...)
platform.provenance.add_event(...)
platform.ticketing.create_membership(...)
platform.book_tickets(...)
platform.reporting.text_report()
platform.analytics.decade_histogram()
platform.save("museum.json")
platform = MuseumPlatform.load("museum.json")
```

## Dispatch (API-like) interface

`platform.dispatch(method, path, payload)` returns
`{"status": int, "data": ...}` or `{"status": int, "error": str}`.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | liveness + counts |
| GET | `/stats` | collection summary |
| GET | `/report` | text report |
| GET | `/analytics` | decades, rankings, tags |
| GET | `/artifacts` | search (query/category/tag/status/...) |
| POST | `/artifacts` | create artifact (201) |
| GET | `/artifacts/{id}` | one artifact |
| PATCH | `/artifacts/{id}` | update fields |
| DELETE | `/artifacts/{id}` | remove artifact |
| GET | `/artifacts/{id}/provenance` | history |
| POST | `/artifacts/{id}/provenance` | add event (201) |
| GET/POST | `/artists`, `/galleries` | list / create |
| GET/POST | `/exhibitions` | list (optional `active_on`) / create |
| GET | `/exhibitions/{id}` | one exhibition |
| GET/POST | `/loans` | list / create |
| POST | `/loans/{id}/activate` `/return` `/cancel` | loan lifecycle |
| GET/POST | `/conservation` | list / schedule |
| GET/POST | `/tickets` | list / book (201) |
| POST | `/tickets/{id}/cancel` `/check-in` | booking lifecycle |
| POST | `/memberships` | create membership (201) |
| GET/POST | `/donations` | list / record |

Unknown routes return 404, invalid input 422, conflicts 409.

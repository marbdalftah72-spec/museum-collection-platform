# CLI guide

Run with `PYTHONPATH=src python3 -m museum_collection <command>`, or
install the project and use the `museum-collection` entry point.

Without `--data`, commands operate on the seeded sample collection.
With `--data PATH`, they load that JSON file and mutating commands
write it back.

| Command | Description |
| --- | --- |
| `demo` | guided tour: report, top values, sample search |
| `stats` | collection statistics as JSON |
| `report` | human readable text report |
| `exhibitions` / `artists` / `galleries` / `loans` | listings |
| `analytics` | decades, averages, rankings, utilisation as JSON |
| `search --query river --category Painting --tag river --sort-by value` | artifact search |
| `list-artifacts --category Painting --status OnDisplay` | filtered list |
| `show art-0001` | one artifact as JSON |
| `add-artifact --title ... --category Painting --medium ... --year 1900` | create |
| `book --exhibition-id exh-0001 --visitor NAME --date 2026-06-01 --quantity 2` | book tickets |
| `export --format csv\|json --kind artifacts\|exhibitions` | export |
| `seed --out museum.json` | write the sample collection to a file |

Examples:

```bash
PYTHONPATH=src python3 -m museum_collection seed --out /tmp/museum.json
PYTHONPATH=src python3 -m museum_collection --data /tmp/museum.json stats
PYTHONPATH=src python3 -m museum_collection --data /tmp/museum.json \
  add-artifact --title "New Work" --category Print \
  --medium "Woodcut" --year 2024 --tags river,print
PYTHONPATH=src python3 -m museum_collection --data /tmp/museum.json \
  book --exhibition-id exh-0001 --visitor "Ada Lovelace" --date 2026-06-05
```

Exit code is 0 on success and 1 on a domain error, with the message on
stderr.

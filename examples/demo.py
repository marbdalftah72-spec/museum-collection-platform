"""Runnable example: build a small collection and report on it.

Run from the project root:
    PYTHONPATH=src python3 examples/demo.py
"""
from museum_collection import MuseumPlatform


def main():
    platform = MuseumPlatform.with_seed_data()
    print(platform.reporting.text_report())
    print("Dispatch example:")
    response = platform.dispatch("GET", "/artifacts", {"category": "Sculpture"})
    for artifact in response["data"]:
        print(f"  {artifact['title']} ({artifact['year_created']})")
    booking = platform.dispatch("POST", "/tickets", {
        "exhibition_id": "exh-0001", "visitor_name": "Ada Lovelace",
        "visit_date": "2026-07-01", "quantity": 2,
    })
    print("Booking:", booking)


if __name__ == "__main__":
    main()

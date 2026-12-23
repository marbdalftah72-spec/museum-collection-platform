"""End-to-end walkthrough using only the public API and seed data.

Run from the repository root:
    PYTHONPATH=src python3 examples/collection_walkthrough.py
"""
from museum_collection import MuseumPlatform


def main() -> dict:
    platform = MuseumPlatform.with_seed_data()
    stats = platform.stats()
    river = platform.search_artifacts(query="river")
    health = platform.dispatch("GET", "/health")
    summary = {
        "artifacts": stats["total_artifacts"],
        "on_display": stats["on_display"],
        "needs_conservation_attention": stats["needs_conservation_attention"],
        "river_matches": [item.id for item in river],
        "health_status": health["status"],
    }
    print(summary)
    return summary


if __name__ == "__main__":
    main()

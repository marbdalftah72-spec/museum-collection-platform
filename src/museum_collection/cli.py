"""Command line interface.

Every command works against the seeded sample collection unless
``--data PATH`` points at a saved JSON collection. Mutating commands
write back to ``--data`` when it is given.
"""
import argparse
import json
import sys

from .api import MuseumPlatform
from .errors import MuseumError
from .utils import format_money


def _load(args):
    if getattr(args, "data", None):
        return MuseumPlatform.load(args.data)
    return MuseumPlatform.with_seed_data()


def _save(args, platform):
    if getattr(args, "data", None):
        platform.save(args.data)


def _print_json(value):
    print(json.dumps(value, indent=2, ensure_ascii=False, default=str))


def build_parser():
    parser = argparse.ArgumentParser(
        prog="museum-collection",
        description="Museum Collection Platform command line interface")
    parser.add_argument("--data", help="path to a saved JSON collection")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("demo", help="print a guided tour of the sample collection")
    sub.add_parser("stats", help="print collection statistics as JSON")
    sub.add_parser("report", help="print the text report")
    sub.add_parser("exhibitions", help="list exhibitions")
    sub.add_parser("artists", help="list artists")
    sub.add_parser("galleries", help="list galleries")
    sub.add_parser("loans", help="list loans")
    sub.add_parser("analytics", help="print analytics as JSON")

    search = sub.add_parser("search", help="search artifacts")
    search.add_argument("--query", default="")
    search.add_argument("--category")
    search.add_argument("--tag")
    search.add_argument("--sort-by", default="title",
                        choices=["title", "year", "value", "newest"])

    listing = sub.add_parser("list-artifacts", help="list artifacts")
    listing.add_argument("--category")
    listing.add_argument("--status")
    listing.add_argument("--condition")

    show = sub.add_parser("show", help="show one artifact as JSON")
    show.add_argument("artifact_id")

    add = sub.add_parser("add-artifact", help="add an artifact")
    add.add_argument("--title", required=True)
    add.add_argument("--category", required=True)
    add.add_argument("--medium", required=True)
    add.add_argument("--year", type=int, required=True)
    add.add_argument("--value-cents", type=int, default=0)
    add.add_argument("--description", default="")
    add.add_argument("--tags", default="", help="comma separated tags")

    book = sub.add_parser("book", help="book exhibition tickets")
    book.add_argument("--exhibition-id", required=True)
    book.add_argument("--visitor", required=True)
    book.add_argument("--date", required=True)
    book.add_argument("--quantity", type=int, default=1)
    book.add_argument("--membership-id", default="")

    export = sub.add_parser("export", help="export artifacts or exhibitions")
    export.add_argument("--format", choices=["csv", "json"], default="csv")
    export.add_argument("--kind", choices=["artifacts", "exhibitions"],
                        default="artifacts")

    seed = sub.add_parser("seed", help="write the sample collection to a file")
    seed.add_argument("--out", required=True)
    return parser


def _demo(platform):
    print("Museum Collection Platform — demo")
    print("=" * 40)
    print(platform.reporting.text_report())
    print("Most valuable artifacts:")
    for artifact in platform.analytics.most_valuable(3):
        print(f"  {artifact.title} ({artifact.year_created}) — "
              f"{format_money(artifact.value_cents)}")
    print("\nSearch for 'river':")
    for artifact in platform.search_artifacts(query="river"):
        print(f"  {artifact.id}  {artifact.title}  [{artifact.category}]")
    return 0


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "seed":
            platform = MuseumPlatform.with_seed_data()
            platform.save(args.out)
            print(f"Seed collection written to {args.out}")
            return 0
        platform = _load(args)
        if args.command == "demo":
            return _demo(platform)
        if args.command == "stats":
            _print_json(platform.stats())
        elif args.command == "report":
            print(platform.reporting.text_report(), end="")
        elif args.command == "exhibitions":
            for e in platform.exhibitions.list_exhibitions():
                print(f"{e.id}  {e.name}  {e.start_date} to {e.end_date}  "
                      f"{len(e.artifact_ids)} artifacts  "
                      f"{format_money(e.ticket_price_cents)}")
        elif args.command == "artists":
            for a in platform.catalog.list_artists():
                years = f"{a.birth_year or '?'}–{a.death_year or '?'}"
                print(f"{a.id}  {a.name}  ({years})  {a.nationality}")
        elif args.command == "galleries":
            for g in platform.catalog.list_galleries():
                print(f"{g.id}  {g.name}  floor {g.floor}  "
                      f"capacity {g.capacity}  {g.theme}")
        elif args.command == "loans":
            for loan in platform.loans.list_loans():
                print(f"{loan.id}  {loan.artifact_id} -> {loan.borrower}  "
                      f"{loan.start_date} to {loan.end_date}  [{loan.status}]")
        elif args.command == "analytics":
            _print_json({
                "decades": platform.analytics.decade_histogram(),
                "average_value_cents": platform.analytics.average_value_cents(),
                "median_value_cents": platform.analytics.median_value_cents(),
                "average_age_years": platform.analytics.average_age_years(2026),
                "artist_ranking": platform.analytics.artist_ranking(),
                "tag_cloud": platform.analytics.tag_cloud(),
                "gallery_utilisation": platform.analytics.gallery_utilisation(),
            })
        elif args.command == "search":
            for a in platform.search_artifacts(
                    query=args.query, category=args.category, tag=args.tag,
                    sort_by=args.sort_by):
                print(f"{a.id}  {a.title}  ({a.year_created})  "
                      f"[{a.category}]  {format_money(a.value_cents)}")
        elif args.command == "list-artifacts":
            for a in platform.search_artifacts(
                    category=args.category, status=args.status,
                    condition=args.condition):
                print(f"{a.id}  {a.accession_number}  {a.title}  "
                      f"[{a.status}/{a.condition}]")
        elif args.command == "show":
            _print_json(platform.catalog.get_artifact(args.artifact_id).to_dict())
        elif args.command == "add-artifact":
            artifact = platform.add_artifact(
                title=args.title, category=args.category, medium=args.medium,
                year_created=args.year, value_cents=args.value_cents,
                description=args.description,
                tags=[t for t in args.tags.split(",") if t.strip()])
            _save(args, platform)
            _print_json(artifact.to_dict())
        elif args.command == "book":
            booking = platform.book_tickets(
                exhibition_id=args.exhibition_id, visitor_name=args.visitor,
                visit_date=args.date, quantity=args.quantity,
                membership_id=args.membership_id)
            _save(args, platform)
            _print_json(booking.to_dict())
        elif args.command == "export":
            if args.format == "json":
                _print_json(platform.snapshot())
            elif args.kind == "exhibitions":
                print(platform.reporting.exhibitions_csv(), end="")
            else:
                print(platform.reporting.artifacts_csv(), end="")
        return 0
    except MuseumError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

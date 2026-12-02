"""A command-line interface to the company's back-office data (Chapter 15).

Run it from the folder that holds tinykit, or install the package:

    python -m tinykit.cli summary
    python -m tinykit.cli revenue --year 2024
    python -m tinykit.cli tickets --category billing
    python -m tinykit.cli check

Exit status: 0 for success, 1 when the data has a problem or a request can't
be met, and 2 for a usage error (argparse's convention).
"""
import argparse
import logging
import statistics
import sys
import time
from collections import Counter
from typing import Any

from tinykit.data import END, TICKET_CATEGORIES, make_company

log = logging.getLogger(__name__)

EXIT_OK, EXIT_PROBLEM, EXIT_USAGE = 0, 1, 2

type Company = dict[str, list[dict[str, Any]]]


def format_cents(cents: int) -> str:
    """Formats cents as dollars: 123456 -> '$1,234.56', -5 -> '-$0.05'.

    A local copy of the idea in Chapter 2, so this module needs only tinykit.data.
    """
    sign = "-" if cents < 0 else ""
    dollars, rest = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{rest:02d}"


def summary(company: Company) -> list[str]:
    """Returns lines giving the size of each table and the invoiced total."""
    active = sum(s["end_date"] is None for s in company["subscriptions"])
    total = sum(i["amount_cents"] for i in company["invoices"])
    unpaid = sum(i["paid_date"] is None for i in company["invoices"])
    return [f"customers   {len(company['customers']):>7,}   ({active:,} active)",
            f"invoices    {len(company['invoices']):>7,}   ({unpaid:,} unpaid)",
            f"tickets     {len(company['tickets']):>7,}",
            f"invoiced    {format_cents(total):>15}"]


def revenue(company: Company, year: int) -> list[tuple[int, int, int]]:
    """Returns (month, invoice count, cents) for each month of year with invoices."""
    counts: Counter[int] = Counter()
    cents: Counter[int] = Counter()
    for invoice in company["invoices"]:
        day = invoice["invoice_date"]
        if day.year == year:
            counts[day.month] += 1
            cents[day.month] += invoice["amount_cents"]
    return [(month, counts[month], cents[month]) for month in sorted(counts)]


def tickets(company: Company,
            category: str | None = None) -> list[tuple[Any, int, float]]:
    """Returns (group, count, median hours to resolve) rows: one per category,
    or, when a category is given, one per priority within it."""
    groups: dict[Any, list[float]] = {}
    for ticket in company["tickets"]:
        if category is None:
            key = ticket["category"]
        elif ticket["category"] == category:
            key = ticket["priority"]
        else:
            continue
        groups.setdefault(key, []).append(ticket["hours_to_resolve"])
    return [(key, len(hours), statistics.median(hours))
            for key, hours in sorted(groups.items())]


def find_problems(company: Company) -> list[str]:
    """Checks the invariants the data promises (Appendix C) and describes each
    violation. An empty list means every check passed."""
    problems = []
    for table, key in [("customers", "customer_id"), ("invoices", "invoice_id"),
                       ("tickets", "ticket_id")]:
        ids = [row[key] for row in company[table]]
        if len(set(ids)) != len(ids):
            problems.append(f"{table}: {len(ids) - len(set(ids))} duplicate ids")
    customers = {c["customer_id"]: c for c in company["customers"]}
    ends = {s["customer_id"]: s["end_date"] for s in company["subscriptions"]}
    previous = None
    for inv in company["invoices"]:
        name, day = inv["invoice_id"], inv["invoice_date"]
        if inv["customer_id"] not in customers:
            problems.append(f"{name}: unknown customer {inv['customer_id']}")
            continue
        signup = customers[inv["customer_id"]]["signup_date"]
        end = ends.get(inv["customer_id"])
        if previous is not None and day < previous:
            problems.append(f"{name}: dated {day}, before the invoice listed first")
        if not signup < day <= END:
            problems.append(f"{name}: dated {day}, outside {signup} to {END}")
        if end is not None and day >= end:
            problems.append(f"{name}: dated {day}, on or after the end date {end}")
        if day.day != min(signup.day, 28):
            problems.append(f"{name}: billed on day {day.day}, not day "
                            f"{min(signup.day, 28)} (signup {signup})")
        previous = day
    times = [t["opened"] for t in company["tickets"]]
    out_of_order = sum(a > b for a, b in zip(times, times[1:]))
    if out_of_order:
        problems.append(f"tickets: {out_of_order} opened before the one listed first")
    for c in company["customers"]:
        if c["referred_by"] is None:
            continue
        referrer = customers.get(c["referred_by"])
        if referrer is None:
            problems.append(f"{c['customer_id']}: unknown referrer {c['referred_by']}")
        elif (referrer["customer_id"] >= c["customer_id"]
              or referrer["signup_date"] > c["signup_date"]):
            problems.append(f"{c['customer_id']}: referred by a later signup, "
                            f"{c['referred_by']}")
    return problems


def positive_int(text: str) -> int:
    """argparse type: an integer of at least 1."""
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError(f"must be at least 1, not {value}")
    return value


def build_parser() -> argparse.ArgumentParser:
    """Builds the parser for the tinykit command and its four subcommands."""
    parser = argparse.ArgumentParser(
        prog="tinykit", description="Reports on the company's back-office data.")
    parser.add_argument("--seed", type=int, default=0, help="data seed (default 0)")
    parser.add_argument("--customers", type=positive_int, default=2000,
                        help="number of customers to simulate (default 2000)")
    parser.add_argument("-v", "--verbose", action="count", default=0,
                        help="log progress to stderr (-v for info, -vv for debug)")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("summary", help="count the records")
    rev = commands.add_parser("revenue", help="invoiced revenue by month")
    rev.add_argument("--year", type=int, required=True)
    tix = commands.add_parser("tickets", help="support tickets by category")
    tix.add_argument("--category", choices=TICKET_CATEGORIES,
                     help="break one category down by priority")
    commands.add_parser("check", help="check the data's invariants")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Runs the command line in argv (default sys.argv[1:]); returns the exit status."""
    # exits with status 2 on a usage error
    args = build_parser().parse_args(argv)
    level = [logging.WARNING, logging.INFO, logging.DEBUG][min(args.verbose, 2)]
    logging.basicConfig(level=level, stream=sys.stderr, force=True,
                        format="%(levelname)s %(name)s: %(message)s")
    start = time.perf_counter()
    company = make_company(seed=args.seed, n_customers=args.customers)
    log.info("simulated %d customers (seed %d) in %.2f s", args.customers,
             args.seed, time.perf_counter() - start)
    match args.command:
        case "summary":
            print("\n".join(summary(company)))
        case "revenue":
            rows = revenue(company, args.year)
            if not rows:
                log.error("no invoices in %d; the data covers 2020 to 2025", args.year)
                return EXIT_PROBLEM
            for month, count, cents in rows:
                print(f"{args.year}-{month:02d}  {count:5,} invoices  "
                      f"{format_cents(cents):>14}")
            total = sum(cents for _, _, cents in rows)
            print(f"total    {sum(c for _, c, _ in rows):6,} invoices  "
                  f"{format_cents(total):>14}")
        case "tickets":
            heading = "priority" if args.category else "category"
            print(f"{heading:<14}{'tickets':>8}{'median hours':>14}")
            for key, count, median in tickets(company, args.category):
                print(f"{key!s:<14}{count:>8,}{median:>14.1f}")
        case "check":
            problems = find_problems(company)
            log.debug("ran the checks on %d invoices", len(company["invoices"]))
            for problem in problems[:10]:
                print(problem)
            if problems:
                log.error("problems found: %d", len(problems))
                return EXIT_PROBLEM
            print("no problems found")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())

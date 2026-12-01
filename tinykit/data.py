"""The company's data: a simulated subscription video-streaming service.

Every function here uses only the standard library and a seeded
random.Random, so the same seed always gives the same records on any
platform. Appendix C describes the generating process and the true
structure behind each dataset.

    make_company(seed=0, n_customers=2000)  -> dict of lists of dicts
    make_catalog(seed=0, n_titles=300)      -> list of dicts
    raw_customer_export(seed=0)             -> str (a messy CSV export)
    raw_ticket_export(seed=0)               -> str (JSON Lines, some bad)
    stream_events(seed=0, n=None)           -> generator of event dicts
    make_network(seed=0)                    -> (nodes, edges)
    referral_edges(company)                 -> list of (referrer, referred)

Money is always an int number of cents. Dates are datetime.date, and
timestamps are naive datetime.datetime values in UTC.
"""
import datetime as _dt
import json as _json
import math as _math
import random as _random
import unicodedata as _ud

START = _dt.date(2020, 1, 1)
END = _dt.date(2025, 12, 31)
SNAPSHOT = _dt.date(2026, 1, 1)

REGIONS = ("north", "south", "east", "west")
REGION_WEIGHTS = (0.30, 0.25, 0.25, 0.20)
CHANNELS = ("search", "social", "referral", "partner")
CHANNEL_WEIGHTS = (0.40, 0.25, 0.20, 0.15)
PLANS = ("basic", "standard", "premium")
PLAN_WEIGHTS = (0.35, 0.45, 0.20)
PLAN_PRICE_CENTS = {"basic": 2999, "standard": 5499, "premium": 7999}
CONTRACTS = ("month-to-month", "one-year", "two-year")
PAYMENT_METHODS = ("electronic", "mailed_check", "bank_transfer", "credit_card")
PAYMENT_WEIGHTS = (0.35, 0.25, 0.20, 0.20)
TICKET_CATEGORIES = ("billing", "technical", "account", "cancellation")
TICKET_WEIGHTS = (0.30, 0.42, 0.23, 0.05)
DEVICES = ("tv", "mobile", "web", "console")
DEVICE_WEIGHTS = (0.45, 0.30, 0.15, 0.10)
GENRES = ("drama", "comedy", "documentary", "thriller", "animation",
          "science fiction", "romance", "reality")

# Add-on packs (sports, extra screens, and so on) priced in whole cents.
ADDON_CENTS = (0, 0, 0, 499, 499, 999, 1499)

FIRST_NAMES = (
    "Ana", "Ben", "Chloé", "Daniel", "Elena", "Farah", "George", "Hana",
    "Ian", "José", "Kenji", "Lena", "Marco", "Nia", "Omar", "Priya",
    "Quinn", "Rosa", "Sam", "Tomás", "Uma", "Victor", "Wei", "Ximena",
    "Yusuf", "Zoë", "Aisha", "Björn", "Carmen", "Dmitri",
)
LAST_NAMES = (
    "Adams", "Brown", "Chen", "Díaz", "Evans", "Fischer", "García", "Haddad",
    "Ito", "Johnson", "Kim", "López", "Müller", "Nguyen", "O'Brien", "Patel",
    "Peña", "Rossi", "Smith", "Østergaard", "Takahashi", "Usman", "Valdez",
    "Walker", "Young", "Zhang", "Kowalski", "Mbeki", "Novak", "Sørensen",
)
EMAIL_DOMAINS = ("example.com", "example.net", "example.org")
ZIP_PREFIX = {"north": "0", "south": "3", "east": "1", "west": "9"}

# Monthly churn model: cancel probability = sigmoid(z) for a customer who
# is free to leave. Contract customers can leave only when a term ends.
HAZARD = {
    "intercept": -2.6,
    "per_month_tenure": -0.02,
    "per_dollar_over_55": 0.02,
    "per_recent_ticket": 0.35,
    "electronic": 0.4,
}
TICKET_RATE_PER_MONTH = 0.18
TICKET_TEXT = {
    "billing": [
        "why did my bill go up",
        "charged twice this month",
        "refund for {month} please",
        "invoice shows the wrong plan, I have {plan}",
        "card declined but I paid",
    ],
    "technical": [
        "video keeps buffering on my {device}",
        "app crashes when I open it on {device}",
        "no sound on {device}",
        "error code {code} when playing",
        "can't log in on {device}",
    ],
    "account": [
        "change my email address",
        "reset my password",
        "add a profile for my kids",
        "update payment method to {payment}",
        "how do I switch to {plan}",
    ],
    "cancellation": [
        "cancel my subscription",
        "please cancel, too expensive",
        "I want to cancel, not watching anymore",
        "how do I cancel before {month}",
    ],
}
TEXT_ENDINGS = ("", "", "", "?", "??", "!", " pls help", " thanks", ".")
MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December")
ERROR_CODES = ("E101", "E204", "E330", "E404", "E512")


def _sigmoid(z):
    return 1.0 / (1.0 + _math.exp(-z))


def _add_months(day, months):
    """Return the date `months` months after `day`, clamped to month end."""
    index = day.year * 12 + (day.month - 1) + months
    year, month = divmod(index, 12)
    month += 1
    if month == 12:
        last = 31
    else:
        last = (_dt.date(year, month + 1, 1) - _dt.timedelta(days=1)).day
    return _dt.date(year, month, min(day.day, last))


def _ascii_fold(text):
    """Remove accents and other marks, for building email addresses."""
    table = {"ø": "o", "Ø": "O", "ß": "ss", "'": ""}
    text = "".join(table.get(ch, ch) for ch in text)
    decomposed = _ud.normalize("NFKD", text)
    return "".join(ch for ch in decomposed if not _ud.combining(ch))


def _typo(rng, text):
    """Swap two adjacent letters at a random position."""
    positions = [i for i in range(len(text) - 1)
                 if text[i].isalpha() and text[i + 1].isalpha()]
    if not positions:
        return text
    i = rng.choice(positions)
    return text[:i] + text[i + 1] + text[i] + text[i + 2:]


def _signup_dates(rng, n_customers):
    """Draw sorted signup dates with growth over time and a weekend bump."""
    days = (END - START).days + 1
    weights = []
    for k in range(days):
        day = START + _dt.timedelta(days=k)
        growth = _math.exp(0.25 * k / 365.25)
        weekend = 1.25 if day.weekday() >= 5 else 1.0
        weights.append(growth * weekend)
    picks = rng.choices(range(days), weights=weights, k=n_customers)
    return sorted(START + _dt.timedelta(days=k) for k in picks)


def make_company(seed=0, n_customers=2000):
    """Simulate the company's records from 2020-01-01 to 2025-12-31.

    Returns a dict with keys "customers", "subscriptions", "invoices",
    and "tickets". Each value is a list of dicts, one per record, in
    id order. Money is in integer cents; dates are datetime.date.
    """
    rng = _random.Random(seed)
    customers, subscriptions, invoices, tickets = [], [], [], []
    taken_emails = set()
    for i, signup in enumerate(_signup_dates(rng, n_customers), start=1):
        customer_id = f"C{i:05d}"
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        region = rng.choices(REGIONS, REGION_WEIGHTS)[0]
        zip_code = ZIP_PREFIX[region] + f"{rng.randrange(1000, 10000)}"
        age = min(90, max(18, round(rng.gauss(45, 15))))
        channel = rng.choices(CHANNELS, CHANNEL_WEIGHTS)[0]
        referred_by = None
        if channel == "referral" and i > 1:
            referred_by = f"C{rng.randrange(1, i):05d}"

        base = f"{_ascii_fold(first)}.{_ascii_fold(last)}".lower()
        email = f"{base}@{rng.choice(EMAIL_DOMAINS)}"
        suffix = 2
        while email in taken_emails:
            email = f"{base}{suffix}@{email.split('@')[1]}"
            suffix += 1
        taken_emails.add(email)

        customers.append({
            "customer_id": customer_id,
            "name": f"{first} {last}",
            "email": email,
            "signup_date": signup,
            "region": region,
            "zip": zip_code,
            "birth_year": signup.year - age,
            "channel": channel,
            "referred_by": referred_by,
        })

        plan = rng.choices(PLANS, PLAN_WEIGHTS)[0]
        p_long = 0.25 + 0.006 * (age - 45)
        r = rng.random()
        if r < p_long:
            contract = "one-year"
        elif r < p_long + 0.15:
            contract = "two-year"
        else:
            contract = "month-to-month"
        monthly = PLAN_PRICE_CENTS[plan] + rng.choice(ADDON_CENTS)
        payment = rng.choices(PAYMENT_METHODS, PAYMENT_WEIGHTS)[0]

        # Walk month by month. Month 0 is the free signup month.
        end_date = None
        own_invoices = []
        recent = []  # ticket counts for the last three months
        month = 0
        while True:
            month_start = _add_months(signup, month)
            if month_start > END:
                break
            if month >= 1:
                invoice_day = _add_months(signup.replace(day=min(signup.day, 28)),
                                          month)
                paid = None
                delay = rng.random()
                if payment in ("electronic", "credit_card"):
                    lag = 0
                elif payment == "bank_transfer":
                    lag = rng.randint(1, 3)
                else:
                    lag = rng.randint(4, 14)
                if delay < 0.04:
                    lag = rng.randint(15, 59)
                if delay > 0.99:
                    lag = None
                if lag is not None:
                    paid_on = invoice_day + _dt.timedelta(days=lag)
                    if paid_on <= END:
                        paid = paid_on
                own_invoices.append({
                    "invoice_id": None,  # numbered after sorting by date
                    "customer_id": customer_id,
                    "invoice_date": invoice_day,
                    "amount_cents": monthly,
                    "paid_date": paid,
                })

            n_tickets = 0
            while rng.random() < TICKET_RATE_PER_MONTH * (1.5 if age >= 65 else 1):
                n_tickets += 1
                if n_tickets >= 4:
                    break
            for _ in range(n_tickets):
                category = rng.choices(TICKET_CATEGORIES[:3],
                                       TICKET_WEIGHTS[:3])[0]
                tickets.append(_ticket(rng, customer_id, month_start, category,
                                       plan, payment))
            recent = (recent + [n_tickets])[-3:]

            if month >= 1:
                term = {"month-to-month": 1, "one-year": 12, "two-year": 24}
                free_to_leave = month % term[contract] == 0
                z = (HAZARD["intercept"]
                     + HAZARD["per_month_tenure"] * month
                     + HAZARD["per_dollar_over_55"] * (monthly - 5500) / 100
                     + HAZARD["per_recent_ticket"] * sum(recent)
                     + HAZARD["electronic"] * (payment == "electronic"))
                if free_to_leave and rng.random() < _sigmoid(z):
                    span = (_add_months(month_start, 1) - month_start).days
                    end_date = month_start + _dt.timedelta(
                        days=rng.randrange(1, span))
                    if end_date > END:
                        end_date = None
                        break
                    if rng.random() < 0.7:
                        opened = end_date - _dt.timedelta(days=rng.randint(1, 10))
                        tickets.append(_ticket(rng, customer_id, opened,
                                               "cancellation", plan, payment,
                                               exact_day=True))
                    break
            month += 1

        invoices.extend(inv for inv in own_invoices
                        if end_date is None or inv["invoice_date"] < end_date)
        subscriptions.append({
            "customer_id": customer_id,
            "plan": plan,
            "contract": contract,
            "monthly_cents": monthly,
            "payment_method": payment,
            "start_date": signup,
            "end_date": end_date,
        })

    invoices.sort(key=lambda inv: (inv["invoice_date"], inv["customer_id"]))
    for k, inv in enumerate(invoices, start=1):
        inv["invoice_id"] = f"I{k:06d}"
    tickets = [t for t in tickets if t["opened"].date() <= END]
    tickets.sort(key=lambda t: (t["opened"], t["customer_id"]))
    for k, ticket in enumerate(tickets, start=1):
        ticket["ticket_id"] = f"T{k:05d}"
    return {
        "customers": customers,
        "subscriptions": subscriptions,
        "invoices": invoices,
        "tickets": tickets,
    }


def _ticket(rng, customer_id, day, category, plan, payment, exact_day=False):
    """Build one support ticket with messy free text."""
    if not exact_day:
        day = day + _dt.timedelta(days=rng.randrange(0, 28))
    opened = _dt.datetime(day.year, day.month, day.day,
                          rng.randrange(0, 24), rng.randrange(0, 60))
    template = rng.choice(TICKET_TEXT[category])
    text = template.format(
        month=MONTH_NAMES[rng.randrange(12)],
        plan=plan,
        device=rng.choices(DEVICES, DEVICE_WEIGHTS)[0],
        code=rng.choice(ERROR_CODES),
        payment=payment.replace("_", " "),
    )
    if rng.random() < 0.3:
        text = text.capitalize()
    if rng.random() < 0.08:
        text = text.upper()
    if rng.random() < 0.08:
        text = _typo(rng, text)
    text += rng.choice(TEXT_ENDINGS)
    if rng.random() < 0.05:
        text = "  " + text + "  "
    medians = {"billing": 6.0, "technical": 20.0, "account": 4.0,
               "cancellation": 2.0}
    hours = round(medians[category] * _math.exp(rng.gauss(0, 0.8)), 1)
    priority = {"billing": 2, "technical": 3, "account": 1, "cancellation": 4}
    return {
        "ticket_id": None,
        "customer_id": customer_id,
        "opened": opened,
        "category": category,
        "priority": priority[category] if rng.random() < 0.8
        else rng.randint(1, 4),
        "hours_to_resolve": hours,
        "text": text,
    }


_TITLE_WORDS = (
    "Night", "River", "Garden", "Signal", "Harbor", "Echo", "Summer",
    "Glass", "Winter", "Orbit", "Shadow", "Café", "Frontier", "Lantern",
    "Paper", "Mountain", "Velvet", "Iron", "Small", "Last", "Hidden",
    "Golden", "Distant", "Silent", "Electric", "Señor", "Kitchen", "Atlas",
)


def make_catalog(seed=0, n_titles=300):
    """Return the streaming catalog: one dict per title, by title_id."""
    rng = _random.Random(seed + 1000)
    titles, seen = [], set()
    while len(titles) < n_titles:
        words = rng.sample(_TITLE_WORDS, rng.choice((1, 2, 2, 3)))
        name = " ".join(words)
        if rng.random() < 0.25:
            name = "The " + name
        if name in seen:
            continue
        seen.add(name)
        kind = "series" if rng.random() < 0.4 else "film"
        titles.append({
            "title_id": f"M{len(titles) + 1:04d}",
            "title": name,
            "kind": kind,
            "genre": rng.choice(GENRES),
            "year": rng.randint(1985, 2025),
            "minutes": rng.randint(22, 60) if kind == "series"
            else rng.randint(75, 165),
            "rating": round(min(5.0, max(1.0, rng.gauss(3.6, 0.7))), 1),
        })
    return titles


def raw_customer_export(seed=0, n_rows=40):
    """Return a messy CSV export of customer records, as a string.

    The export mixes date formats, money written as text, blank and
    padded fields, a duplicated row, a quoted field with a comma, a
    non-numeric charge, and an impossible birth year. Appendix C lists
    every planted problem.
    """
    company = make_company(seed, n_customers=n_rows)
    rng = _random.Random(seed + 2000)
    lines = ["customer_id,name,email,signup_date,region,plan,monthly_charge,"
             "birth_year"]
    for cust, sub in zip(company["customers"], company["subscriptions"]):
        day = cust["signup_date"]
        style = rng.random()
        if style < 0.6:
            date_text = day.isoformat()
        elif style < 0.85:
            date_text = f"{day.month}/{day.day}/{day.year}"
        else:
            date_text = day.strftime("%d %b %Y")
        cents = sub["monthly_cents"]
        charge = f"{cents // 100}.{cents % 100:02d}"
        if rng.random() < 0.3:
            charge = "$" + charge
        region = cust["region"]
        if rng.random() < 0.2:
            region = region.upper()
        if rng.random() < 0.1:
            region = " " + region + " "
        name = cust["name"]
        if "," in name or rng.random() < 0.1:
            name = f'"{name.split()[1]}, {name.split()[0]}"'
        row = [cust["customer_id"], name, cust["email"], date_text, region,
               sub["plan"], charge, str(cust["birth_year"])]
        lines.append(",".join(row))
    # Planted problems, at fixed positions so Appendix C can list them.
    parts = lines[5].split(",")
    parts[6] = "n/a"
    lines[5] = ",".join(parts)
    parts = lines[9].split(",")
    parts[4] = ""
    lines[9] = ",".join(parts)
    parts = lines[14].split(",")
    parts[7] = "1890"
    lines[14] = ",".join(parts)
    lines.insert(21, lines[20])
    parts = lines[30].split(",")
    parts[3] = "2025-02-30"
    lines[30] = ",".join(parts)
    return "\n".join(lines) + "\n"


def raw_ticket_export(seed=0, n_rows=30):
    """Return support tickets as JSON Lines text, with a few bad lines.

    One line is truncated, one has a missing field, one has the wrong
    type for priority, and one is blank.
    """
    company = make_company(seed, n_customers=200)
    out = []
    for ticket in company["tickets"][:n_rows]:
        record = dict(ticket)
        record["opened"] = ticket["opened"].isoformat()
        out.append(_json.dumps(record, ensure_ascii=False))
    out[4] = out[4][: len(out[4]) // 2]
    bad = _json.loads(out[11])
    del bad["category"]
    out[11] = _json.dumps(bad, ensure_ascii=False)
    bad = _json.loads(out[17])
    bad["priority"] = "high"
    out[17] = _json.dumps(bad, ensure_ascii=False)
    out.insert(23, "")
    return "\n".join(out) + "\n"


def stream_events(seed=0, n=None, start=_dt.datetime(2025, 12, 1)):
    """Yield viewing events lazily, in time order, forever if n is None.

    Each event is a dict with keys "time", "customer_id", "title_id",
    "device", "action" ("play", "pause", "stop"), and "position" (the
    second of the title being watched). Sessions interleave, so events
    of one customer are spread through the stream.
    """
    rng = _random.Random(seed + 3000)
    now = start
    open_sessions = {}
    count = 0
    while n is None or count < n:
        now += _dt.timedelta(seconds=rng.expovariate(1 / 4))
        if open_sessions and rng.random() < 0.55:
            customer_id = rng.choice(sorted(open_sessions))
            session = open_sessions[customer_id]
            session["position"] += rng.randint(30, 900)
            if rng.random() < 0.3:
                action = "stop"
                del open_sessions[customer_id]
            else:
                action = rng.choice(("pause", "play"))
        else:
            customer_id = f"C{rng.randint(1, 2000):05d}"
            if customer_id in open_sessions:
                continue
            session = {
                "title_id": f"M{rng.randint(1, 300):04d}",
                "device": rng.choices(DEVICES, DEVICE_WEIGHTS)[0],
                "position": 0,
            }
            open_sessions[customer_id] = session
            action = "play"
        yield {
            "time": now.replace(microsecond=0),
            "customer_id": customer_id,
            "title_id": session["title_id"],
            "device": session["device"],
            "action": action,
            "position": session["position"],
        }
        count += 1


_CITIES = (
    ("ORIGIN", "origin"), ("NYC", "edge"), ("BOS", "edge"), ("ATL", "edge"),
    ("MIA", "edge"), ("CHI", "edge"), ("DAL", "edge"), ("DEN", "edge"),
    ("PHX", "edge"), ("LAX", "edge"), ("SFO", "edge"), ("SEA", "edge"),
    ("IAD", "edge"),
)
_LINKS = (
    ("ORIGIN", "IAD", 4), ("ORIGIN", "CHI", 9), ("ORIGIN", "DAL", 14),
    ("IAD", "NYC", 5), ("IAD", "ATL", 11), ("NYC", "BOS", 4),
    ("BOS", "CHI", 18), ("ATL", "MIA", 10), ("ATL", "DAL", 15),
    ("CHI", "DEN", 16), ("DAL", "DEN", 12), ("DAL", "PHX", 15),
    ("DEN", "PHX", 11), ("PHX", "LAX", 7), ("LAX", "SFO", 8),
    ("SFO", "SEA", 14), ("DEN", "SEA", 22), ("CHI", "NYC", 15),
    ("MIA", "DAL", 23),
)


def make_network(seed=0):
    """Return the content-delivery network as (nodes, edges).

    nodes is a list of (name, kind) pairs; edges is a list of
    (a, b, latency_ms) triples for undirected links. The seed adds
    0 to 2 ms of jitter to each latency, so seed=0 isn't the bare table.
    """
    rng = _random.Random(seed + 4000)
    edges = [(a, b, ms + rng.randint(0, 2)) for a, b, ms in _LINKS]
    return list(_CITIES), edges


def referral_edges(company):
    """Return (referrer_id, referred_id) pairs from the customers table."""
    return [(c["referred_by"], c["customer_id"])
            for c in company["customers"] if c["referred_by"] is not None]

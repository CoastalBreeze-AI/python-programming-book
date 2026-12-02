"""Chapter 7 lab: Listings 7.16, 7.17.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch07_support_tickets_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 7.16 ----
from collections import Counter

from tinykit.data import TICKET_CATEGORIES, make_company
from tinykit.text import TICKET_RULES, classify

tickets = make_company()["tickets"]
predicted = [classify(t["text"], TICKET_RULES) for t in tickets]
pairs = Counter([(t["category"], p) for t, p in zip(tickets, predicted)])

columns = list(TICKET_CATEGORIES) + ["unknown"]
print(f"{'true / predicted':<16}" + "".join([f"{c[:8]:>9}" for c in columns]))
for truth in TICKET_CATEGORIES:
    print(f"{truth:<16}" + "".join([f"{pairs[truth, c]:>9,}" for c in columns]))

correct = sum([pairs[c, c] for c in TICKET_CATEGORIES])
print(f"accuracy: {correct:,} of {len(tickets):,} = {correct / len(tickets):.1%}")
misses = [t["text"] for t, p in zip(tickets, predicted) if p == "unknown"]
print("first misses:", misses[:4])


# ---- Listing 7.17 ----
import re
from collections import Counter

from tinykit.data import PLANS, make_catalog, make_company
from tinykit.text import extract_codes, name_key, normalize, slugify

company = make_company()
tickets = company["tickets"]
codes = Counter([code for t in tickets for code in extract_codes(t["text"])])
print("error codes:", codes.most_common())
print("tickets with a lowercase code:",
      sum([bool(re.search(r"\be\d{3}\b", t["text"])) for t in tickets]))

# Which tickets name a plan, and is it the plan the customer is
# on?
plan_of = {s["customer_id"]: s["plan"] for s in company["subscriptions"]}
plan_word = re.compile(r"\b(" + "|".join(PLANS) + r")\b")
named = [(t, plan_word.search(normalize(t["text"]))) for t in tickets]
named = [(t, m.group(1)) for t, m in named if m]
other = [t["text"] for t, plan in named if plan != plan_of[t["customer_id"]]]
print(len(named), "tickets name a plan;", len(other), "name a different plan")

titles = [m["title"] for m in make_catalog() if not m["title"].isascii()]
for title in titles[:4]:
    print(f"  {title:<26} -> {slugify(title)}")
slugs = [slugify(m["title"]) for m in make_catalog()]
print(len(titles), "titles with accents;", len(set(slugs)), "distinct slugs of",
      len(slugs))

matches = 0
for c in company["customers"]:
    local = c["email"].split("@")[0].rstrip("0123456789")
    matches += local == name_key(c["name"]).replace(" ", ".")
print(f"emails that match the name key: {matches:,} of {len(company['customers']):,}")
print(name_key("  PEN\u0303A, José "), "|", name_key("Karen Østergaard"), "|",
      name_key("Liam O\u2019Brien"))

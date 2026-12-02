"""Chapter 2 lab: Listings 2.23, 2.24.

Generated from the chapter by tools/listings.py, so it matches the printed
code; regenerate it rather than editing it. Run it from the folder that holds
tinykit (the repository's root, or Instructor Materials/Labs), for example:
    python -X utf8 labs/ch02_starting_tinykit_lab.py
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
"""
import os
import sys

# Make tinykit, in the folder above this one, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 2.23 ----
from tinykit.data import make_company
from tinykit.money import format_money

company = make_company()
invoices = company["invoices"]
print(len(invoices), "invoices; the first is", invoices[0])

# Chapter 3 explains for and if. Read the loop as: for each
# invoice in the
# list, if it is dated in 2025, run the three indented lines.
count = 0
total_cents = 0
total_dollars = 0.0
for invoice in invoices:
    if invoice["invoice_date"].year == 2025:
        count += 1
        total_cents += invoice["amount_cents"]
        total_dollars += invoice["amount_cents"] / 100

print("invoices in 2025:            ", count)
print("2025 revenue, integer cents: ", total_cents, "=", format_money(total_cents))
print("2025 revenue, float dollars: ", total_dollars)
print("as cents again:              ", total_dollars * 100)
print("truncated to int cents:      ", int(total_dollars * 100))
print("rounded to the cent:         ", round(total_dollars, 2))
print("error in dollars:            ", total_dollars - total_cents / 100)


# ---- Listing 2.24 ----
from tinykit.data import PLAN_PRICE_CENTS
from tinykit.money import add_tax, apply_rate, format_money, split_cents

# A premium bill with an extra-screens add-on, shared by a
# family of three.
bill = PLAN_PRICE_CENTS["premium"] + 499
print("monthly bill:     ", format_money(bill))

shares = split_cents(bill, 3)
print("exact shares:     ", shares, "sum", sum(shares))

each = round(bill / 100 / 3, 2)
print("float shares:     ", each, each, each, "sum", round(each * 3, 2))

# A 15 percent family discount, then 8.25 percent sales tax.
discounted = bill - apply_rate(bill, "0.15")
print("after discount:   ", format_money(discounted))
print("with tax:         ", format_money(add_tax(discounted, "0.0825")))
print("each pays:        ", split_cents(add_tax(discounted, "0.0825"), 3))

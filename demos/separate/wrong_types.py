"""Chapter 15 demonstration: Listing 15.10.

Generated from the chapter, so it matches the printed code.
It stops with an AttributeError on purpose.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/separate/wrong_types.py
"""


# ---- Listing 15.10 ----
import datetime as dt
from typing import Literal, Protocol, TypedDict

type Category = Literal["billing", "technical", "account", "cancellation"]


class Ticket(TypedDict):
    """The keys of a ticket record, and the type of each value."""
    ticket_id: str
    opened: dt.datetime
    category: Category
    priority: int


class HasCents(Protocol):
    """Anything with an amount in cents, whatever its class."""
    amount_cents: int


def first[T](items: list[T]) -> T:
    """The first item; a checker knows it has the items' type."""
    return items[0]


def total_cents(items: list[HasCents]) -> int:
    """The sum of the amounts."""
    return sum(item.amount_cents for item in items)


# All three lines are wrong, a checker rejects each, and Python
# runs them.
print(first("not a list"))
bad: Ticket = {"ticket_id": "T00001", "priority": "high"}
print(bad, Category.__value__)
print(total_cents([2999, 5499]))

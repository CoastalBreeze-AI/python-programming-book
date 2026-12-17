"""Chapter 1 demonstrations: Listings 1.1, 1.7, 1.8, 1.9.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch01_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 1.1 ----
from fractions import Fraction
from math import comb

# B[n] from the recurrence: the sum of comb(n + 1, k) * B[k],
# for k from 0 to n, is 0.
B = [Fraction(1)]
for n in range(1, 9):
    total = sum(comb(n + 1, k) * B[k] for k in range(n))
    B.append(-total / (n + 1))

for n, value in enumerate(B):
    print(f"B{n} = {value}")


# ---- Listing 1.7 ----
from tinykit.data import make_company

company = make_company(seed=0)
for name, records in company.items():
    print(f"{name:<14} {len(records):>6,} records")

print(company["customers"][0])


# ---- Listing 1.8 ----
BLANK = "_"


def run(machine, tape_text, start="start", max_steps=10_000, trace=False):
    """Runs a Turing machine and returns (state, tape text, steps).

    machine maps (state, symbol) to (new state, symbol to write, move), where
    move is "L" or "R". The machine halts when no rule matches.
    """
    # position -> symbol; absent means blank
    tape = dict(enumerate(tape_text))
    state, head, steps = start, 0, 0
    while steps < max_steps:
        symbol = tape.get(head, BLANK)
        if trace:
            cells = "".join(tape.get(i, BLANK) for i in range(-1, len(tape_text) + 1))
            print(f"{steps:>3}  {state:<6} head={head:>2}  {cells}")
        if (state, symbol) not in machine:
            break  # no rule: halt
        state, tape[head], move = machine[(state, symbol)]
        head += 1 if move == "R" else -1
        steps += 1
    used = [i for i, s in tape.items() if s != BLANK]
    if not used:
        return state, "", steps  # the tape is all blank
    text = "".join(tape.get(i, BLANK) for i in range(min(used), max(used) + 1))
    return state, text, steps


# Adds 1 to a binary number: move right to its end, then carry
# leftward.
INCREMENT = {
    ("start", "0"): ("start", "0", "R"),
    ("start", "1"): ("start", "1", "R"),
    ("start", BLANK): ("carry", BLANK, "L"),
    ("carry", "1"): ("carry", "0", "L"),
    ("carry", "0"): ("done", "1", "L"),
    ("carry", BLANK): ("done", "1", "L"),
}

print(run(INCREMENT, "1011", trace=True))
for number in ["0", "111", "100111"]:
    print(number, "+ 1 ->", run(INCREMENT, number)[1])


# ---- Listing 1.9 ----
BUDGET = 100_000  # steps we are willing to watch a program run


class OutOfSteps(Exception):
    """Raised when a watched program uses up its step budget."""


# a one-element list, so the functions below can change it
steps_left = [0]


def tick():
    """Counts one step of a looping program."""
    steps_left[0] -= 1
    if steps_left[0] < 0:
        raise OutOfSteps


def make_trouble(halts):
    """Builds the program that does the opposite of what halts predicts."""
    def trouble(f):
        if halts(f, f):
            while True:  # predicted to halt, so loop forever
                tick()
        return "halted"  # predicted to loop, so halt at once
    return trouble


def watch(f, x):
    """Runs f(x) for at most BUDGET steps and reports what we saw."""
    steps_left[0] = BUDGET
    try:
        f(x)
        return "halted"
    except OutOfSteps:
        return f"still running after {BUDGET:,} steps"


def always_yes(f, x):
    return True


def always_no(f, x):
    return False


for candidate in [always_yes, always_no]:
    trouble = make_trouble(candidate)
    predicted = "halts" if candidate(trouble, trouble) else "loops"
    print(f"{candidate.__name__:<10} predicts trouble(trouble) {predicted:<5}; "
          f"observed: {watch(trouble, trouble)}")

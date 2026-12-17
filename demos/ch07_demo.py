"""Chapter 7 demonstrations: Listings 7.2, 7.7, 7.9, 7.12, 7.18, 7.19, 7.20.

Generated from the chapter, so it matches the printed code.
Printed numbers match the book's, except timings, memory sizes, and anything
that depends on string hashing.
Run it from the folder that contains demos/ and tinykit/:
    python -X utf8 demos/ch07_demo.py
"""
import os
import sys

# Make tinykit, in the folder above demos/, importable.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


# ---- Listing 7.2 ----
import time


def build_with_plus(pieces):
    text = ""
    for piece in pieces:
        text += piece
    return text


def build_with_plus_shared(pieces):
    text = ""
    for piece in pieces:
        # a second reference to the same string
        previous = text
        text += piece
    return text


def build_with_join(pieces):
    return "".join(pieces)


for n in [25_000, 50_000, 100_000]:
    pieces = [f"T{i:05d}," for i in range(n)]
    times = []
    for build in [build_with_plus, build_with_plus_shared, build_with_join]:
        start = time.perf_counter()
        build(pieces)
        times.append((time.perf_counter() - start) * 1000)
    print(f"n={n:>7,}  +=: {times[0]:6.1f} ms   += shared: {times[1]:7.1f} ms"
          f"   join: {times[2]:4.1f} ms")


# ---- Listing 7.7 ----
import unicodedata

typed = "Pe\u00f1a"          # n with tilde as one code point
pasted = "Pen\u0303a"        # n, then a combining tilde
for form in ["NFC", "NFD", "NFKC", "NFKD"]:
    a = unicodedata.normalize(form, typed)
    b = unicodedata.normalize(form, pasted)
    print(f"{form:<4}  equal: {a == b!s:<5}  lengths: {len(a)} {len(b)}")

print()
for text in ["ﬁnal", "Ｅ４０４", "x²", "½", "Ⅻ"]:
    nfc = unicodedata.normalize("NFC", text)
    nfkc = unicodedata.normalize("NFKC", text)
    print(f"{text!r:>8}  NFC {nfc!r:>8}  NFKC {nfkc!r:>8}")

print()
for a, b in [("STRASSE", "straße"), ("ZOË", "zoë")]:
    print(f"{a} vs {b}:  lower {a.lower() == b.lower()!s:<5}  "
          f"casefold {a.casefold() == b.casefold()}")
print("İ.lower():", [f"U+{ord(ch):04X}" for ch in "İ".lower()])
print("ß.upper():", "ß".upper(), " ß.casefold():", "ß".casefold())


# ---- Listing 7.9 ----
for ch in ["A", "é", "€", "😀"]:
    data = ch.encode("utf-8")
    bits = " ".join([f"{byte:08b}" for byte in data])
    print(f"{ch}  U+{ord(ch):05X}  {len(data)} byte(s)  {bits}")

text = "Zoë paid €5"
data = text.encode("utf-8")
print(len(text), "code points,", len(data), "bytes")
print("UTF-16:", len(text.encode("utf-16-le")), "bytes;",
      "UTF-32:", len(text.encode("utf-32-le")), "bytes")
# Every byte of a multibyte character has its high bit set, so
# an ASCII
# byte such as a space or a comma is never part of one.
print([byte >= 0x80 for byte in "€".encode("utf-8")])


# ---- Listing 7.12 ----
import re
import time

patterns = {
    "(a+)+$": re.compile(r"(a+)+$"),     # the dangerous pattern
    # matches exactly the same strings
    "a+$": re.compile(r"a+$"),
    # possessive: never gives back an a
    "(a++)+$": re.compile(r"(a++)+$"),
}

for n in [16, 18, 20, 22, 24]:
    # almost matches, then fails at the end
    text = "a" * n + "b"
    cells = []
    for name, pattern in patterns.items():
        start = time.perf_counter()
        assert pattern.match(text) is None
        cells.append(f"{name} {(time.perf_counter() - start) * 1000:7.3f} ms")
    print(f"n={n}   " + "   ".join(cells))


# ---- Listing 7.18 ----
import random
import re
import time

# binary operators and their precedence
OPERATORS = {"|": 1, "cat": 2}
# unary operators, applied at once
POSTFIX = {"*", "+", "?"}


def to_postfix(pattern):
    """Convert a pattern to a postfix list of tokens, with explicit "cat"
    tokens for concatenation, using Dijkstra's shunting-yard method."""
    output, stack = [], []
    previous_ends_operand = False
    for ch in pattern:
        starts_operand = ch not in OPERATORS and ch not in POSTFIX and ch != ")"
        # Two operands side by side mean concatenation: make it
        # explicit.
        tokens = ["cat", ch] if previous_ends_operand and starts_operand else [ch]
        for token in tokens:
            if token in OPERATORS:
                while (stack and stack[-1] != "("
                       and OPERATORS[stack[-1]] >= OPERATORS[token]):
                    output.append(stack.pop())
                stack.append(token)
            elif token == "(":
                stack.append(token)
            elif token == ")":
                while stack and stack[-1] != "(":
                    output.append(stack.pop())
                if not stack:
                    raise ValueError(f"unbalanced ) in {pattern!r}")
                stack.pop()
            # a literal, ".", or a postfix operator
            else:
                output.append(token)
        previous_ends_operand = ch not in OPERATORS and ch != "("
    while stack:
        if stack[-1] == "(":
            raise ValueError(f"unbalanced ( in {pattern!r}")
        output.append(stack.pop())
    return output


# ---- Listing 7.19 ----
def build_nfa(pattern):
    """Build an NFA by Thompson's construction.

    Returns (edges, start, accept). edges maps a state number to a list of
    (label, target) pairs; label is a character, "." for any character, or
    None for an empty (epsilon) move.
    """
    edges = {}
    # a stack of (start, accept) pairs
    fragments = []

    def new_state():
        state = len(edges)
        edges[state] = []
        return state

    def pop():
        if not fragments:
            raise ValueError(f"missing operand in {pattern!r}")
        return fragments.pop()

    for token in to_postfix(pattern):
        if token == "cat":
            second, first = pop(), pop()
            edges[first[1]].append((None, second[0]))
            fragments.append((first[0], second[1]))
            continue
        start, accept = new_state(), new_state()
        if token == "|":
            second, first = pop(), pop()
            edges[start] += [(None, first[0]), (None, second[0])]
            edges[first[1]].append((None, accept))
            edges[second[1]].append((None, accept))
        elif token in POSTFIX:
            inner = pop()
            edges[start].append((None, inner[0]))
            edges[inner[1]].append((None, accept))
            # zero occurrences allowed
            if token in "*?":
                edges[start].append((None, accept))
            if token in "*+":             # loop back for more
                edges[inner[1]].append((None, inner[0]))
        else:
            edges[start].append((token, accept))
        fragments.append((start, accept))
    if len(fragments) != 1:
        raise ValueError(f"cannot parse {pattern!r}")
    return edges, fragments[0][0], fragments[0][1]


# ---- Listing 7.20 ----
def closure(edges, states):
    """Return every state reachable from states by empty moves alone."""
    seen, todo = set(states), list(states)
    while todo:
        state = todo.pop()
        for label, target in edges[state]:
            if label is None and target not in seen:
                seen.add(target)
                todo.append(target)
    return seen


def nfa_fullmatch(nfa, text):
    """Return True if the NFA accepts all of text. Each step costs at most
    the number of states, so the time is O(len(text) * states)."""
    edges, start, accept = nfa
    current = closure(edges, {start})
    for ch in text:
        moved = {target for state in current
                 for label, target in edges[state]
                 if label == ch or label == "."}
        current = closure(edges, moved)
        if not current:
            return False
    return accept in current


# Check the matcher against re on random patterns and texts.
rng = random.Random(7)
pieces = ["a", "b", ".", "(a|b)", "(ab)", "a*", "b+", "(a|b)?", "(ba)*"]
checked = matched = disagreements = 0
for _ in range(300):
    pattern = "".join([rng.choice(pieces) for _ in range(rng.randint(1, 4))])
    nfa = build_nfa(pattern)
    for _ in range(20):
        text = "".join([rng.choice("ab") for _ in range(rng.randint(0, 8))])
        expected = re.fullmatch(pattern, text) is not None
        checked, matched = checked + 1, matched + expected
        disagreements += nfa_fullmatch(nfa, text) != expected
print(f"{checked:,} checks against re.fullmatch ({matched:,} matches), "
      f"{disagreements} disagreements")
print("postfix of (a+)+:", to_postfix("(a+)+"),
      "| states:", len(build_nfa("(a+)+")[0]))

nested = build_nfa("(a+)+")
for n in [24, 1_000, 100_000]:
    text = "a" * n + "b"
    start = time.perf_counter()
    result = nfa_fullmatch(nested, text)
    elapsed = (time.perf_counter() - start) * 1000
    print(f"n={n:>7,}  NFA: {result}  {elapsed:8.1f} ms")

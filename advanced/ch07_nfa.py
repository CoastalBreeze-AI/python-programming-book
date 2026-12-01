import random
import re
import time

OPERATORS = {"|": 1, "cat": 2}          # binary operators and their precedence
POSTFIX = {"*", "+", "?"}               # unary operators, applied at once


def to_postfix(pattern):
    """Convert a pattern to a postfix list of tokens, with explicit "cat"
    tokens for concatenation, using Dijkstra's shunting-yard method."""
    output, stack = [], []
    previous_ends_operand = False
    for ch in pattern:
        starts_operand = ch not in OPERATORS and ch not in POSTFIX and ch != ")"
        # Two operands side by side mean concatenation: make it explicit.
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
            else:                         # a literal, ".", or a postfix operator
                output.append(token)
        previous_ends_operand = ch not in OPERATORS and ch != "("
    while stack:
        if stack[-1] == "(":
            raise ValueError(f"unbalanced ( in {pattern!r}")
        output.append(stack.pop())
    return output


def build_nfa(pattern):
    """Build an NFA by Thompson's construction.

    Returns (edges, start, accept). edges maps a state number to a list of
    (label, target) pairs; label is a character, "." for any character, or
    None for an empty (epsilon) move.
    """
    edges = {}
    fragments = []                        # a stack of (start, accept) pairs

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
            if token in "*?":             # zero occurrences allowed
                edges[start].append((None, accept))
            if token in "*+":             # loop back for more
                edges[inner[1]].append((None, inner[0]))
        else:
            edges[start].append((token, accept))
        fragments.append((start, accept))
    if len(fragments) != 1:
        raise ValueError(f"cannot parse {pattern!r}")
    return edges, fragments[0][0], fragments[0][1]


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

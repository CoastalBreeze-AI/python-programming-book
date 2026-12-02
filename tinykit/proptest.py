"""A small property-based testing tool (Chapter 15).

A property is a function that should succeed for every input it accepts.
given() calls it on many random inputs drawn from generators. When an input
makes it fail, the tool shrinks that input to a smaller one that still fails,
and reports both, with the seed that reproduces the run.
"""
import datetime as dt
import functools
import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Gen[T]:
    """A source of random values of one kind, and a way to make them smaller.

    draw(rng) returns a random value. shrink(value) returns a list of simpler
    candidates, simplest first; an empty list means the value can't shrink.
    """

    draw: Callable[[random.Random], T]
    shrink: Callable[[T], list[T]]


def _toward(value: int, target: int) -> list[int]:
    """Integers between target and value, nearest to target first, without value."""
    candidates = []
    step = value - target
    while step != 0:
        candidates.append(value - step)
        # halve toward zero
        step = step // 2 if step > 0 else -(-step // 2)
    return candidates


def integers(lo: int, hi: int) -> Gen[int]:
    """Integers from lo to hi inclusive, shrinking toward 0 (or the end nearest it)."""
    if lo > hi:
        raise ValueError(f"empty range: lo={lo} is greater than hi={hi}")
    target = min(max(0, lo), hi)
    edges = sorted({lo, hi, target})

    def draw(rng: random.Random) -> int:
        # boundaries find many bugs, so try them often
        if rng.random() < 0.1:
            return rng.choice(edges)
        return rng.randint(lo, hi)

    return Gen(draw, lambda value: _toward(value, target))


def sampled_from[T](options: Sequence[T]) -> Gen[T]:
    """One of the options, shrinking toward the options listed first."""
    choices = list(options)
    if not choices:
        raise ValueError("sampled_from needs at least one option")
    index = integers(0, len(choices) - 1)
    return Gen(lambda rng: choices[index.draw(rng)],
               lambda value: [choices[i] for i in index.shrink(choices.index(value))])


def lists[T](gen: Gen[T], max_len: int = 10) -> Gen[list[T]]:
    """Lists of up to max_len values from gen, shrinking by removing, then by
    shrinking single elements."""

    def draw(rng: random.Random) -> list[T]:
        return [gen.draw(rng) for _ in range(rng.randint(0, max_len))]

    def shrink(items: list[T]) -> list[list[T]]:
        n = len(items)
        candidates: list[list[T]] = [[]] if n else []
        size = n // 2
        # remove a block of `size` elements, halving the size
        while size >= 1:
            for start in range(0, n - size + 1, size):
                candidates.append(items[:start] + items[start + size:])
            size //= 2
        for i, item in enumerate(items):
            for smaller in gen.shrink(item):
                candidates.append(items[:i] + [smaller] + items[i + 1:])
        return candidates

    return Gen(draw, shrink)


def text(alphabet: str = "abc", max_len: int = 10) -> Gen[str]:
    """Strings of up to max_len characters from alphabet, shrinking like lists."""
    chars = lists(sampled_from(alphabet), max_len)
    return Gen(lambda rng: "".join(chars.draw(rng)),
               lambda s: ["".join(c) for c in chars.shrink(list(s))])


def dates(lo: dt.date, hi: dt.date) -> Gen[dt.date]:
    """Dates from lo to hi inclusive, shrinking toward lo."""
    days = integers(0, (hi - lo).days)
    return Gen(lambda rng: lo + dt.timedelta(days=days.draw(rng)),
               lambda d: [lo + dt.timedelta(days=n)
                          for n in days.shrink((d - lo).days)])


@dataclass(frozen=True)
class Failure:
    """A counterexample: the inputs that failed first, and the shrunk inputs."""

    seed: int
    run: int
    original: tuple[Any, ...]
    shrunk: tuple[Any, ...]
    error: Exception
    steps: int

    def __str__(self) -> str:
        def show(args: tuple[Any, ...]) -> str:
            return "(" + ", ".join(repr(a) for a in args) + ")"

        return (f"property failed on run {self.run} (seed {self.seed})\n"
                f"  first failing input: {show(self.original)}\n"
                f"  shrunk in {self.steps} steps to: {show(self.shrunk)}\n"
                f"  error: {type(self.error).__name__}: {self.error}")


def _error(prop: Callable[..., Any], args: tuple[Any, ...]) -> Exception | None:
    """Runs prop(*args) and returns the exception it raised, or None."""
    try:
        prop(*args)
    # any failure counts, not only AssertionError
    except Exception as exc:
        return exc
    return None


def shrink_failure(prop: Callable[..., Any], gens: Sequence[Gen[Any]],
                   args: tuple[Any, ...], error: Exception,
                   max_steps: int = 1000) -> tuple[tuple[Any, ...], Exception, int]:
    """Greedily shrinks failing args: replaces one argument at a time with its
    first smaller candidate that still fails, until no candidate fails."""
    steps = 0
    improved = True
    while improved and steps < max_steps:
        improved = False
        for i, gen in enumerate(gens):
            for candidate in gen.shrink(args[i]):
                # a careless shrinker could loop forever
                if candidate == args[i]:
                    continue
                trial = args[:i] + (candidate,) + args[i + 1:]
                trial_error = _error(prop, trial)
                if trial_error is not None:
                    args, error, improved = trial, trial_error, True
                    steps += 1
                    break
            if improved:
                break
    return args, error, steps


def find_failure(prop: Callable[..., Any], gens: Sequence[Gen[Any]], *,
                 runs: int = 200, seed: int = 0) -> Failure | None:
    """Calls prop on `runs` random inputs; returns the first failure, shrunk,
    or None if every run passed."""
    rng = random.Random(seed)
    for run in range(1, runs + 1):
        args = tuple(gen.draw(rng) for gen in gens)
        error = _error(prop, args)
        if error is not None:
            shrunk, last_error, steps = shrink_failure(prop, gens, args, error)
            return Failure(seed, run, args, shrunk, last_error, steps)
    return None


class PropertyFailed(AssertionError):
    """Raised by a property that failed; unittest reports it as a failure."""


def given(*gens: Gen[Any], runs: int = 200,
          seed: int = 0) -> Callable[[Callable[..., Any]], Callable[..., None]]:
    """Decorator: turns prop(*values) into a test that checks it on random values.

    Any leading arguments, such as self in a unittest method, are passed through.
    """
    def decorate(prop: Callable[..., Any]) -> Callable[..., None]:
        @functools.wraps(prop)
        def check(*leading: Any) -> None:
            bound = functools.partial(prop, *leading)
            failure = find_failure(bound, gens, runs=runs, seed=seed)
            if failure is not None:
                raise PropertyFailed(str(failure)) from failure.error
        return check
    return decorate

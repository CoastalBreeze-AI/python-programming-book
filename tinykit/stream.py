"""Lazy stages for the company's viewing-event stream (Chapter 11).

Every stage takes an iterable of event dicts and returns an iterator, so
stages compose into pipelines that hold only a little state at a time.
The decorators timed and retry wrap any function.
"""
import datetime as dt
import functools
import itertools
import json
import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from typing import Any

Event = dict[str, Any]


def timed(func: Callable[..., Any]) -> Callable[..., Any]:
    """Wrap func so that each call appends its duration to wrapper.seconds.

    Timing a generator function measures only the creation of the
    generator, not the work done later when it is consumed.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            wrapper.seconds.append(time.perf_counter() - start)

    wrapper.seconds = []
    return wrapper


def retry(times: int = 3,
          exceptions: tuple[type[BaseException], ...] = (Exception,),
          sleep: Callable[[float], None] = time.sleep,
          delay: float = 0.1) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Return a decorator that makes up to times attempts at each call.

    Only the listed exceptions cause a retry; any other propagates at
    once, and so does the last failure. The wait doubles after each
    failure (delay, 2 * delay, ...). Pass a fake sleep in tests.
    """
    if times < 1:
        raise ValueError(f"times must be at least 1, got {times}")

    def decorate(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == times:
                        raise
                    sleep(delay * 2 ** (attempt - 1))

        return wrapper

    return decorate


def take(events: Iterable[Event], n: int) -> Iterator[Event]:
    """Return an iterator over the first n events, reading no more than n."""
    return itertools.islice(events, n)


def only(events: Iterable[Event], **fields: Any) -> Iterator[Event]:
    """Yield the events whose fields equal the given values.

    For example, only(events, action="stop", device="tv") keeps the stops
    on TVs. A field that an event lacks raises KeyError.
    """
    for event in events:
        if all(event[name] == value for name, value in fields.items()):
            yield event


def sessions(events: Iterable[Event]) -> Iterator[Event]:
    """Yield each viewing session when its "stop" event arrives.

    A session opens with a "play" from a customer who has no open session
    and closes at that customer's next "stop"; the plays and pauses in
    between belong to it. Each session is a dict with keys customer_id,
    title_id, device, start, end, seconds (wall-clock length), watched
    (the position reached in the title), and events. Sessions still open
    when the input ends are not yielded. Memory grows with the number of
    open sessions, not with the length of the stream.
    """
    open_sessions: dict[str, Event] = {}
    for event in events:
        customer_id = event["customer_id"]
        session = open_sessions.get(customer_id)
        if session is None:
            # A pause or stop with no open session means the
            # input began
            # partway through that session, which can't be
            # measured.
            if event["action"] == "play":
                open_sessions[customer_id] = {
                    "customer_id": customer_id,
                    "title_id": event["title_id"],
                    "device": event["device"],
                    "start": event["time"],
                    "events": 1,
                }
            continue
        session["events"] += 1
        if event["action"] == "stop":
            del open_sessions[customer_id]
            session["end"] = event["time"]
            session["seconds"] = int((event["time"] - session["start"]).total_seconds())
            session["watched"] = event["position"]
            yield session


# Windows are aligned to this instant, so windows whose length
# divides a
# day start at midnight, and every length gives one unbroken
# sequence.
_EPOCH = dt.datetime(2000, 1, 1)


def window_start(when: dt.datetime, width: dt.timedelta) -> dt.datetime:
    """Return the start of the tumbling window of the given width holding when."""
    return _EPOCH + (when - _EPOCH) // width * width


def window_counts(events: Iterable[Event],
                  minutes: int) -> Iterator[tuple[dt.datetime, int]]:
    """Yield (start, count) for consecutive tumbling windows of events.

    Events must arrive in time order. Windows with no events are yielded
    with a count of 0, and the last window, which may be partial, is
    yielded when the input ends. Raises ValueError for out-of-order input.
    """
    if minutes <= 0:
        raise ValueError(f"minutes must be positive, got {minutes}")
    width = dt.timedelta(minutes=minutes)
    current, count = None, 0
    for event in events:
        start = window_start(event["time"], width)
        if current is None:
            current = start
        elif start < current:
            raise ValueError(f"event at {event['time']} is out of time order")
        while current < start:
            yield current, count
            current, count = current + width, 0
        count += 1
    if current is not None:
        yield current, count


def top_titles(sessions: Iterable[Event], k: int) -> list[tuple[str, int]]:
    """Return the k title ids with the most sessions, as (title_id, count)."""
    return Counter(session["title_id"] for session in sessions).most_common(k)


def _to_json(value: Any) -> str:
    """Convert a date or datetime to ISO 8601 text, for json.dumps."""
    # datetime is a subclass of date
    if isinstance(value, dt.date):
        return value.isoformat()
    raise TypeError(f"can't write {type(value).__name__} as JSON")


def batched_write(records: Iterable[Event], path, size: int = 1000) -> int:
    """Write records to path as JSON Lines, size at a time; return the count.

    Dates and datetimes become ISO 8601 strings. Only one batch of records
    is held in memory at once.
    """
    count = 0
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        for batch in itertools.batched(records, size):
            file.write("".join(json.dumps(r, default=_to_json) + "\n" for r in batch))
            count += len(batch)
    return count


def read_events(path) -> Iterator[Event]:
    """Yield events from a JSON Lines file, turning "time" back into a datetime.

    The file stays open while the generator is suspended, and closes when
    the generator is exhausted or closed.
    """
    with open(path, encoding="utf-8") as file:
        for line in file:
            event = json.loads(line)
            event["time"] = dt.datetime.fromisoformat(event["time"])
            yield event

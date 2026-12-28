"""Local simulators for the three hosted APIs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Feed:
    warehouse: str
    stream: str


@dataclass(frozen=True)
class Event:
    tick: int
    sequence: int
    sku: str
    delta: int


class Source:
    def __init__(self, streams):
        self._streams = streams

    def read(self, feed: Feed, after: tuple[int, int | float] | None, size: int) -> list[Event]:
        events = sorted(self._streams[feed], key=lambda e: (e.tick, e.sequence))
        return [e for e in events if after is None or (e.tick, e.sequence) > after][:size]


class Ledger:
    def __init__(self):
        self.stock = {}
        self._seen = set()

    def apply(self, feed: Feed, event: Event, key: str) -> None:
        if key in self._seen:
            return
        sku = (feed.warehouse, event.sku)
        self.stock[sku] = self.stock.get(sku, 0) + event.delta
        self._seen.add(key)


class Checkpoints:
    def __init__(self):
        self.data = {}

    def read(self, feed: Feed) -> str | None:
        return self.data.get(feed)

    def write(self, feed: Feed, text: str) -> None:
        self.data[feed] = text

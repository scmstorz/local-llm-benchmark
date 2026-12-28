from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    tenant: str
    campaign: str
    snapshot: int


@dataclass(frozen=True)
class Batch:
    rows: tuple[tuple[int, str], ...]
    next_after: int | None

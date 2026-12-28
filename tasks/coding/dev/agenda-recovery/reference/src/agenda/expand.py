from datetime import timedelta
from .clock import to_utc


def expand(series, changes, clock, start, end):
    if start > end:
        raise ValueError("reversed query")
    if start == end:
        return []
    latest = {}
    for key, slot, revision, moved, minutes in changes:
        prior = latest.get((key, slot))
        if prior is None or revision >= prior[0]:
            latest[key, slot] = revision, moved, minutes

    rows = []
    for key, first, count, duration, fold in series:
        for i in range(count):
            slot = first + timedelta(weeks=i)
            _, local, override = latest.get((key, slot), (None, slot, None))
            if local is None:
                continue
            utc = to_utc(local, clock, fold)
            if utc is None:
                continue
            finish = utc + timedelta(minutes=duration if override is None else override)
            if utc < end and start < finish:
                rows.append((key, slot, utc, finish))
    return sorted(rows, key=lambda row: (row[2], row[0], row[1]))

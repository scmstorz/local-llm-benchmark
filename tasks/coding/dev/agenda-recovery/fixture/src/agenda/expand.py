from datetime import timedelta
from .clock import to_utc


def expand(series, changes, clock, start, end):
    rows = []
    for key, first, count, duration, fold in series:
        base = to_utc(first, clock, fold)
        for i in range(count):
            utc = base + timedelta(weeks=i)
            if start <= utc < end:
                rows.append((key, first + timedelta(weeks=i), utc, utc + timedelta(minutes=duration)))
    return rows

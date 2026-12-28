from datetime import timedelta


def to_utc(local, clock, fold):
    offset, transitions = clock
    candidates = []
    since = None
    for until, new in transitions:
        value = local - timedelta(minutes=offset)
        if (since is None or value >= since) and value < until:
            candidates.append(value)
        since, offset = until, new
    value = local - timedelta(minutes=offset)
    if since is None or value >= since:
        candidates.append(value)
    if candidates:
        return candidates[-1] if fold else candidates[0]
    return None

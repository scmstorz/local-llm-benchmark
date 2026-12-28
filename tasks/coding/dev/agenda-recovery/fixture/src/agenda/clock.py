from datetime import timedelta


def to_utc(local, clock, fold):
    offset, transitions = clock
    for at, after in transitions:
        if at <= local:
            offset = after
    return local - timedelta(minutes=offset)

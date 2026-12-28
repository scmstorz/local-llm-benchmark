from .position import decode, encode
from .posting import post


def sync(source, ledger, checkpoints, feed, page_size=100):
    if page_size <= 0:
        raise ValueError("invalid page size")
    cursor = decode(checkpoints.read(feed))
    count = 0
    while page := source.read(feed, cursor, page_size):
        for event in page:
            post(ledger, feed, event)
            checkpoints.write(feed, encode(event))
            cursor = event.tick, event.sequence
            count += 1
    return count

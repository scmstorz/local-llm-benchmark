from .position import decode, encode
from .posting import post


def sync(source, ledger, checkpoints, feed, page_size=100):
    if page_size <= 0:
        raise ValueError("invalid page size")
    cursor = decode(checkpoints.read(feed))
    count = 0
    while page := source.read(feed, cursor, page_size):
        for event in page:
            checkpoints.write(feed, encode(event))
            post(ledger, feed, event)
            count += 1
        cursor = decode(encode(page[-1]))
        if len(page) < page_size:
            break
    return count

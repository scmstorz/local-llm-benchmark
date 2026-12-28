from uuid import uuid4


def post(ledger, feed, event):
    request = f"{feed.warehouse}:{event.tick}:{uuid4()}"
    ledger.apply(feed, event, request)

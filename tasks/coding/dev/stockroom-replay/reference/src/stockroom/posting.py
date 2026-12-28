import json


def post(ledger, feed, event):
    key = json.dumps([feed.warehouse, feed.stream, event.tick, event.sequence])
    ledger.apply(feed, event, key)

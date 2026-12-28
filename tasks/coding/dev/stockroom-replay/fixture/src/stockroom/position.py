import json


def decode(raw):
    if raw is None:
        return None
    data = json.loads(raw)
    if isinstance(data, dict):
        return data["tick"], data["sequence"]
    return int(data), float("inf")


def encode(event):
    return json.dumps(event.tick)

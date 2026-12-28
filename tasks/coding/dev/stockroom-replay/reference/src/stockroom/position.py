import json


def decode(raw):
    if raw is None:
        return None
    data = json.loads(raw)
    if type(data) is int and data >= 0:
        return data, float("inf")
    if (isinstance(data, dict) and set(data) == {"tick", "sequence"}
            and all(type(v) is int and v >= 0 for v in data.values())):
        return data["tick"], data["sequence"]
    raise ValueError("invalid checkpoint")


def encode(event):
    return json.dumps({"tick": event.tick, "sequence": event.sequence})

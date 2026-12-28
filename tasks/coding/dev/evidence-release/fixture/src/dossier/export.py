from .catalog import lookup


def preview(records):
    return [record[3] for record in records]


def publish(records, aliases, roots, as_of):
    table = lookup(records)
    items = [(i, key, table[key][3], []) for i, key in enumerate(roots, 1) if key in table]
    return {"roots": [item[0] for item in items], "items": items}

from .catalog import catalogue


def preview(records):
    return [record[3] for record in records]


def publish(records, aliases, roots, as_of):
    resolve, proof = catalogue(records, aliases, as_of)
    selected = list(dict.fromkeys(resolve(key) for key in roots))
    selected = [key for key in selected if key in proof]
    numbers = {}
    todo = selected[::-1]
    while todo:
        key = todo.pop()
        if key not in numbers:
            numbers[key] = len(numbers) + 1
            todo.extend(reversed(proof[key][1]))
    items = [(number, key, proof[key][0], [numbers[c] for c in proof[key][1]])
             for key, number in numbers.items()]
    return {"roots": [numbers[k] for k in selected], "items": items}

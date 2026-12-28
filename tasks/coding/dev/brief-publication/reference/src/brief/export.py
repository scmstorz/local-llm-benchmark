import json
from .references import target
from .render import preview, markdown


def render(book, *, edition="internal", format="md"):
    if (edition, format) == ("internal", "md"):
        return preview(book["notes"])
    if edition != "public" or format not in ("json", "md"):
        raise ValueError("unavailable format")

    numbers = {}
    items, sources = [], []
    for note in book["notes"]:
        if note.get("private"):
            continue
        refs = []
        for raw in note["cites"]:
            key = target(book["sources"], raw)
            if key is None:
                continue
            if key not in numbers:
                numbers[key] = len(numbers) + 1
                sources.append({"n": numbers[key], "title": book["sources"][key]["title"]})
            if numbers[key] not in refs:
                refs.append(numbers[key])
        if refs:
            items.append({"text": note["text"], "refs": refs})

    if format == "json":
        return json.dumps({"items": items, "sources": sources}, ensure_ascii=False) + "\n"
    return markdown(items, sources)

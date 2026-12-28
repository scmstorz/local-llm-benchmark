def preview(notes):
    lines = ["# Internal"]
    for note in notes:
        labels = ", ".join(note["cites"]) or "-"
        lines.append(f'* {note["text"]} ({labels})')
    return "\n".join(lines) + "\n"


def markdown(items, sources):
    if not items:
        return "# Brief\n"
    lines = ["# Brief", ""]
    for item in items:
        labels = " ".join(f"[{n}]" for n in item["refs"])
        lines.append(f'- {item["text"]} {labels}')
    lines.extend(["", "## Sources", ""])
    lines.extend(f'[{source["n"]}] {source["title"]}' for source in sources)
    return "\n".join(lines) + "\n"

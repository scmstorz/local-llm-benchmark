def preview(notes):
    lines = ["# Internal"]
    for note in notes:
        labels = ", ".join(note["cites"]) or "-"
        lines.append(f'* {note["text"]} ({labels})')
    return "\n".join(lines) + "\n"

from .positions import length, remap


def merge(text, left, right, marks):
    boundary = {0: 0}
    pos = 0
    for i, character in enumerate(text, 1):
        pos += length(character)
        boundary[pos] = i

    def check(a, b):
        if type(a) is not int or type(b) is not int or a not in boundary or b not in boundary or a > b:
            raise ValueError("invalid offsets")

    for key, a, b in marks:
        check(a, b)
    distinct = {}
    for a, b, value in [*left, *right]:
        check(a, b)
        if a != b or value:
            distinct[a, b, value] = None
    edits = sorted(distinct, key=lambda e: (e[0], e[1]))
    pieces, pos = [], 0
    for a, b, replacement in edits:
        if a < pos:
            raise ValueError("overlapping edits")
        pieces.extend((text[boundary[pos]:boundary[a]], replacement))
        pos = b
    pieces.append(text[boundary[pos]:])
    return ("".join(pieces), *remap(edits, marks))

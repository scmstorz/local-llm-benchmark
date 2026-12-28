def length(s):
    return len(s.encode("utf-16-le")) // 2


def remap(edits, marks):
    def offset(pos, after):
        delta = sum(length(value) - (b - a) for a, b, value in edits
                    if b < pos or b == pos and (a < b or after))
        return pos + delta

    kept, stale = [], []
    for key, start, end in marks:
        if any(a < b and a < end and b > start for a, b, value in edits):
            stale.append(key)
        else:
            kept.append((key, offset(start, True), offset(end, start == end)))
    return kept, stale

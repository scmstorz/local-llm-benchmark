from .positions import remap


def merge(text, left, right, marks):
    # <<<<<<< browser
    edits = list(left)
    # ||||||| base
    # edits = sorted(left)
    # =======
    # edits = sorted(left + right)
    # >>>>>>> reviewers
    for start, end, value in reversed(edits):
        text = text[:start] + value + text[end:]
    return (text, *remap(edits, marks))

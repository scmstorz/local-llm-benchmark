import json
from .export import render


def main(argv, stdin, stdout, stderr):
    if argv:
        stderr.write("Cannot export brief\n")
        return 2
    try:
        book = json.load(stdin)
    except ValueError:
        stderr.write("Cannot export brief\n")
        return 2
    stdout.write(render(book))
    return 0

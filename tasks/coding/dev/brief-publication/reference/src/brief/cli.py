import json
from .export import render


def main(argv, stdin, stdout, stderr):
    try:
        options = {}
        if len(argv) % 2:
            raise ValueError
        for flag, value in zip(argv[::2], argv[1::2]):
            if flag not in ("--edition", "--format"):
                raise ValueError
            options[flag[2:]] = value
        result = render(json.load(stdin), **options)
    except ValueError:
        stderr.write("Cannot export brief\n")
        return 2
    stdout.write(result)
    return 0

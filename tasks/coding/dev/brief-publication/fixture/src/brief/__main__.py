import sys
from .cli import main

raise SystemExit(main(sys.argv[1:], sys.stdin, sys.stdout, sys.stderr))

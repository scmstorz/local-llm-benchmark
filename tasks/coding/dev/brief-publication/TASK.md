# Add a publishable edition to the offline research brief

Editors currently get a private Markdown preview of their notes. We need
one publishable version for the website and an equivalent JSON export for
the archive. Private notes and restricted sources must stay out of both.
Some reference identifiers are aliases from earlier imports.

Implement the public edition through the library and command line. Follow
docs/editions.md and docs/format.md. Keep the existing default preview
byte-for-byte compatible. The example input illustrates the import format.
Only edit src/brief/cli.py, src/brief/export.py, src/brief/render.py and
src/brief/references.py. Keep the existing public entry points. Use only the
standard library. Do not write files.

# API and editorial rules

The existing render(book) function returns the internal preview. Add
render(book, *, edition="internal", format="md"). The allowed combinations
are internal/md, public/md and public/json. Other choices raise ValueError.
Never mutate a book. Different calls, including different editions of the
same book, are independent.

Each book has a list of notes and a sources dictionary keyed by nonempty
case-sensitive identifiers. A note has text and an ordered cites list of
identifiers. A source has either title (canonical) or alias (one target
identifier). Notes and sources may have a boolean private flag, default
false. Other metadata is ignored. All strings are nonempty single lines.
The input has this shape, but links may be broken, cyclic or very deep.

For the public edition only:

1. Drop private notes before inspecting their citations. Keep remaining
   notes in input order. Do not merge notes even if the texts match.
2. Follow aliases transitively until a canonical source is found. Stop at
   any private entry, including a private alias. Omit just that citation
   without examining the rest of that path. There can be thousands of
   links. Unreferenced sources are irrelevant.
3. An unknown identifier or a cycle on any visited, unrestricted path is
   an editorial error. Fail the complete export with ValueError. Never
   leak identifiers or source details in CLI diagnostics.
4. Deduplicate surviving citations per note by canonical identifier,
   preserving first use. Drop notes with no remaining citations. Number
   canonical sources from 1 across the entire export in first appearance
   order, reusing numbers even if aliases differ. Two sources with equal
   titles can still be distinct. Publish only the fields in the format
   specification.

# Browser review contract

merge(text, left, right, marks) returns (edited_text, surviving_marks, stale_ids).
Each reviewer supplies an unordered list of (start, end, replacement) tuples
in the ORIGINAL string, using half-open UTF-16 code unit offsets. No Unicode
normalisation. Strings contain Unicode scalar values. Offsets must be integers
(not booleans) on scalar boundaries, within [0, length] and start <= end.
All inputs have the specified shapes and strings. Validate even empty edits.
Raise ValueError for invalid offsets or conflicts. Never mutate the inputs.

An insertion has start == end. Ignore empty insertions. Identical edit tuples
occur once in the union, even if repeated within one branch. No other edit
is a no-op, even a replacement by the same spelling. Nonempty source ranges
may touch but may not overlap. An insertion strictly inside such a range is
a conflict. At a boundary, emit a range ending there, then all insertions in
left list order followed by right list order, then a range starting there.
Apply edits simultaneously, without feeding one branch's offsets to the other.

Each mark is (unique_string_id, start, end). Keep input order in both output
lists. A nonempty highlight becomes stale if a replaced source range shares
any of its original characters. A cursor (start == end) becomes stale only
strictly inside a replaced range. Surviving highlights still cover the same
original characters and include interior insertions, excluding insertions
on either edge. A surviving cursor sits AFTER insertions at its boundary and
BEFORE a replacement starting there. Output offsets are also UTF-16 units.
Moving text by deleting and reinserting it does not rescue stale marks.

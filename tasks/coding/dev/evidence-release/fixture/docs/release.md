# Release API

publish(records, aliases, roots, as_of) returns a dict with two keys:
"roots", a list of integer citation numbers, and "items", a list of
(number, canonical_id, text, citations) tuples. Numbers start at 1.
citations is a list of integers, one per evidence group (including repeats).
Do not include any other fields. All inputs are reusable. Never modify them.

records is an unordered list of (id, revision, state, text, groups). For
each id use the highest integer revision <= as_of. In a tie, last record
in input order wins. Only "public" is eligible. A withdrawal or private
revision hides earlier material. Revision history and aliases are separate.
Aliases map old string ids to ids or other aliases. Follow them for roots
and dependencies only. An alias key is never a record id. Treat loops,
missing ids and unavailable records as absent. Inputs have the given types.

groups is a list of lists of string ids. Each group is mandatory but the
members are alternatives. A note with no groups is a primary observation
(depth 0). An empty group is impossible to support. In successive rounds
admit every remaining public item for which every group has at least one
previously admitted member. Round number is depth, beginning with primary
observations at round 0. Stop at a fixed point. Circular references alone
prove nothing. A finite path out of a cycle may make claims admissible.

For each group cite its admitted member with the lowest depth, then the
lexicographically smallest canonical id (Python string order). Keep group
order. Select grounded roots in requested order, resolving aliases and
dropping duplicate canonical roots after the first. Traverse these proofs
in depth-first PREORDER, assigning the next number at first encounter,
before visiting the selected citations in group order. Reuse shared numbers.
Emit only visited items, in number order. A requested root may already have
a number because it was cited by an earlier root.

Example: R requires [B,A] and [B]. A and B are primary sources. With roots
[R,B], visit R, A, B, emit roots [1,3] and give R the citations [2,3].
Long chains of at least 1,500 links must work under default recursion limits.
The preview(records) function is internal. It returns all texts in input
order, including private ones, and must keep that exact behaviour.

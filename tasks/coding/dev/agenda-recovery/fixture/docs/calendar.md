# Persisted calendar v2

expand(series, changes, clock, start, end) returns a list of tuples
(series_id, original_local, start_utc, end_utc). All times are naive datetime
objects at minute precision. A UTC interval is half open. Return every
meeting overlapping [start, end), even if it began earlier. An empty query
returns []. Reject a reversed query with ValueError. Sort by start_utc,
series_id, original_local in that order. Do not coalesce concurrent meetings.

series is a list of (unique string id, first local start, count, duration
in positive elapsed minutes, fold). Generate count weekly slots by LOCAL
calendar arithmetic, including the first. A skipped local time still consumes
a slot. fold is 0 for the earlier UTC instant, 1 for the later. Apply fold
only to ambiguous starts. Compute the end by adding elapsed minutes in UTC.

clock is (initial_offset_minutes, transitions). Each transition is a pair
(UTC datetime, new_offset_minutes), sorted strictly by UTC. The new offset
takes effect at that instant. Local = UTC + offset. Gaps have no UTC instant
and are skipped. Backward shifts may yield two instants. Offsets need not be
whole hours. Example: at 01:00 UTC a change from +60 to +120 skips local
02:00..02:59. An import can span any number of changes, with at most two
possible instants per local time. No overflow or leap seconds.

changes is an unordered list of (series_id, original_local, revision,
new_local_or_None, duration_override_or_None). Match ORIGINAL slots even if
the old local time was in a gap or outside the query. Ignore unknown slots.
For each slot, highest integer revision wins, with later list position
breaking ties. A None destination cancels. Otherwise replace the start,
keeping the original duration when the override is None. A later change may
reinstate a cancellation. Apply the clock to the final local time using the
series fold. A move into a gap suppresses that slot. Inputs are reusable and
must not be modified.

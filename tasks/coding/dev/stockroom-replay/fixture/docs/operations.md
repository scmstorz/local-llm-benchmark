# Worker contract

sync(source, ledger, checkpoints, feed, page_size=100) drains one feed
until an empty page, even after a short page. Return the number of source
rows successfully processed during this invocation, including accepted
replays. Reject a non-positive integer page size with ValueError before I/O.
Pass page_size unchanged. Do not read ahead of durably completed rows.
One worker runs per feed. There are no concurrent appends in a single run.

The hosted clients expose only these methods (see services.py for types).

- source.read(feed, after, size) returns a list in ascending numeric
  (tick, sequence) order, strictly after the supplied pair or from the
  beginning for None. Both components are nonnegative integers. The pair is
  unique only inside one feed. New events can appear later at the same tick.
- ledger.apply(feed, event, key) is durable. A previously applied operation
  with the same string key is acknowledged without applying the delta again.
  Keys are global across feeds. Use a deterministic, unambiguous key per
  (warehouse, stream, tick, sequence). There is no lookup or rollback API.
- checkpoints.read(feed) returns None or JSON text. A JSON integer from v1
  means the entire tick is complete (all future sequences at that tick too).
  Resume after it using (tick, float("inf")). A v2 record is a JSON object
  with exactly "tick" and "sequence". Reject malformed or invalid stored
  checkpoints with ValueError, including booleans, negative values and
  fractional numbers. Never silently rewind.
- checkpoints.write(feed, text) replaces one record atomically. Write a v2
  record immediately after each acknowledged event, before doing more work.
  Never advance past an unacknowledged event. An empty sync writes nothing.

Pass service exceptions through immediately without retrying. Either write
service may fail before OR after its change becomes durable. A later call
must safely resume using only the hosted clients. A feed's warehouse and
stream names are arbitrary nonempty Unicode strings, including punctuation.
Do not modify data supplied by the clients.

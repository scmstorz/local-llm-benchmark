# Bulletin delivery · release notes

Both preview and dispatch read the same SQLite statement. Use one read-only
statement with parameters :tenant, :campaign, :snapshot, :after and :take.
It returns exactly (reader, address) rows, at most :take, in ascending
numeric reader order. The preview calls it directly.

* Reader numbers are positive and local to a tenant. Each row is a full
  replacement. As of the inclusive snapshot tick, the most recent row for
  that tenant and reader wins. Break ties by greatest revision. If disabled,
  NULL or blank at that instant, there is no address. Never fall back to an
  older address. Addresses are ASCII. Strip surrounding ASCII spaces and
  lowercase the result.
* Keep the smallest eligible reader number per normalized address in
  the whole snapshot. Ignore any address already recorded in receipts
  for this tenant AND this campaign. Receipt addresses are normalized.
* The exclusive reader cursor :after applies to those global winners.
  Start at zero. Filtering and deduplication precede the page size limit.

A Job fixes the tenant, campaign and tick. batch(db, job, after=0, size=50)
returns Batch(rows, next_after) with a tuple of at most size query rows.
Use db.execute(sql, params) with the audience.sql statement and the named
parameter dictionary once per batch. Fetch size + 1 to detect continuation.
Only if there is another row, next_after is the last reader
actually returned. Otherwise it is None, even on an exactly full page.
An integer size below 1 must raise ValueError before querying. Do not write
receipts, commit, close the connection or change its settings.

WITH ranked AS (
    SELECT reader, enabled, lower(trim(email)) AS address,
           row_number() OVER (PARTITION BY reader ORDER BY changed DESC, revision DESC) AS position
    FROM subscriptions
    WHERE tenant = :tenant AND changed <= :snapshot
), winners AS (
    SELECT min(reader) AS reader, address
    FROM ranked
    WHERE position = 1 AND enabled = 1 AND address <> ''
    GROUP BY address
)
SELECT reader, address
FROM winners
WHERE reader > :after AND NOT EXISTS (
    SELECT 1 FROM receipts r
    WHERE r.tenant = :tenant AND r.campaign = :campaign AND r.address = winners.address
)
ORDER BY reader
LIMIT :take;

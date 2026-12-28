WITH history AS (
    SELECT reader, enabled, lower(trim(email)) AS address,
           row_number() OVER (PARTITION BY reader ORDER BY changed DESC, revision DESC) AS position
    FROM subscriptions
    WHERE tenant = :tenant AND changed <= :snapshot
)
SELECT reader, address
FROM history
WHERE position = 1 AND enabled = 1 AND address <> ''
ORDER BY reader;

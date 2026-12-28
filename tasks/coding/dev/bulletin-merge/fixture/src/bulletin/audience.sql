<<<<<<<<< consent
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
||||||||| base
SELECT reader, email AS address
FROM subscriptions
WHERE tenant = :tenant AND enabled = 1
ORDER BY reader;
=========
WITH contacts AS (
    SELECT min(reader) AS reader, lower(trim(email)) AS address
    FROM subscriptions
    WHERE tenant = :tenant AND enabled = 1
    GROUP BY lower(trim(email))
)
SELECT reader, address
FROM contacts
WHERE reader > :after AND NOT EXISTS (
    SELECT 1 FROM receipts r
    WHERE r.tenant = :tenant AND r.campaign = :campaign AND r.address = contacts.address
)
ORDER BY reader
LIMIT :take;
>>>>>>>>> batching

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

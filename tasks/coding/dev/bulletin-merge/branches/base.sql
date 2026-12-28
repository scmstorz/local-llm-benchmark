SELECT reader, email AS address
FROM subscriptions
WHERE tenant = :tenant AND enabled = 1
ORDER BY reader;

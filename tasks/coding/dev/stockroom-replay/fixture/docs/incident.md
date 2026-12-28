# Extract from the warehouse log

All adjustments change stock by a delta. Product P starts at zero.

    east / deliveries        tick   sequence   sku   delta
                             710       9        P     +6
                             710      10        P     -1
                             711       2        P     +4

With a one-row page the next query returned tick 711. Expected stock
after the sync was 9. On a canary installation the team tried moving
the checkpoint write after the ledger call. This is what happened next.

    ledger applied    (north, intake, 102, 3)  pencils +8
    client timeout awaiting receipt
    process restarted on another host
    ledger applied    (north, intake, 102, 3)  pencils +8

The two stores share the same hosted services. Their worker processes
are separate, may restart with fresh clients and have no durable local disk.

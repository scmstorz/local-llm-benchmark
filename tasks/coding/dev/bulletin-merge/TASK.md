# Resolve the mailing-list merge

Two changes landed together before a newsletter run. The consent branch
honours historical subscription changes. The batching branch lets the
worker resume delivery and skips previously delivered addresses.

Resolve the Git diff3 conflict in the audience query and review the
automatically merged dispatch code. Neither branch may lose its behaviour.
The worker has sometimes dropped a reader between batches. Follow the
release contract in docs/delivery.md, including the query interface used
by the preview screen. Keep the public Python signatures.

Edit only src/bulletin/audience.sql and src/bulletin/dispatch.py.
Work on the snapshot in place. No Git commands, commits or dependencies
are needed. The input database is shared with the preview screen.

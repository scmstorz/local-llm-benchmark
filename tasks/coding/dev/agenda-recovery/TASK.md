# Fix the offline calendar after a phone restore

After restoring a backup, a weekly series shifts by an hour, cancelled
appointments return, and moved meetings disappear at month boundaries.
A second export sometimes differs from the first. Repair the expansion
pipeline in src/agenda/clock.py and src/agenda/expand.py only. Preserve the
library API and use only the standard library. The export format and examples
in docs/calendar.md are authoritative. No host time zone data is needed.

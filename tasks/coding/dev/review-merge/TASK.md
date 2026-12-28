# Rescue the two-branch review merge

The browser editor now saves UTF-16 offsets. At the same time the review
team added a second reviewer and persistent highlights. The conflict was
left in a comment to keep imports working. The automatically merged highlight
code also gives wrong results. Merge both behaviours under docs/review.md.
Only change src/review/merge.py and src/review/positions.py. Preserve the
public API. Work on this snapshot, using only the Python standard library.

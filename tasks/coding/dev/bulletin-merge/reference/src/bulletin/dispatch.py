from pathlib import Path

from .types import Batch, Job


QUERY = Path(__file__).with_name("audience.sql").read_text(encoding="utf-8")


def query_scope(job):
    return dict(tenant=job.tenant, snapshot=job.snapshot)


def batch(db, job: Job, after: int = 0, size: int = 50) -> Batch:
    if size < 1:
        raise ValueError("invalid batch size")
    params = query_scope(job)
    params.update(campaign=job.campaign, after=after, take=size + 1)
    rows = db.execute(QUERY, params).fetchall()
    next_after = rows[size - 1][0] if len(rows) > size else None
    return Batch(tuple(rows[:size]), next_after)

"""One immutable event per version. A verified event is also a checkpoint."""
import asyncio
import os
from dataclasses import asdict, dataclass
from math import isfinite
from time import monotonic


class Pause(Exception):
    """No automatic replay is safe."""


@dataclass(frozen=True)
class View:
    session: str
    url: str
    fingerprint: str
    target: str
    observed_at: str
    tick: float

    def check(self, current, risk):
        seconds = float(os.getenv("AURA_TTL_" + risk.upper(), "2" if risk == "click" else "5"))
        if not isfinite(seconds) or not 0 <= monotonic() - self.tick <= seconds:
            raise Pause("Expired observation. Refresh and review.")
        if (self.session, self.url, self.fingerprint, self.target) != (
            current.session, current.url, current.fingerprint, current.target
        ):
            raise Pause("Session, page or target changed. Review before continuing.")


class Journal:
    def __init__(self, dsn, task_id):
        self.dsn = dsn
        self.task_id = task_id
        self.version = 0

    async def latest(self, checkpoint=False):
        return await asyncio.to_thread(self._latest, checkpoint)

    def _latest(self, checkpoint):
        import psycopg
        with psycopg.connect(self.dsn, connect_timeout=5) as db:
            cur = db.execute(
                """SELECT version,event,snapshot FROM aura_memory
                   WHERE task_id=%s AND (%s OR event='verified')
                   ORDER BY version DESC LIMIT 1""", (self.task_id, not checkpoint))
            return cur.fetchone()

    async def append(self, event, data, guard=None):
        await asyncio.to_thread(self._append, event, data, guard)

    def _append(self, event, data, guard):
        import psycopg
        from psycopg.types.json import Jsonb
        expected = self.version
        try:
            with psycopg.connect(self.dsn, connect_timeout=5) as db:
                # Optimistic compare and append. Concurrent writers compete for
                # the same primary key even when both see the same max(version).
                cur = db.execute(
                    """INSERT INTO aura_memory(task_id,version,event,snapshot)
                       SELECT %s,%s,%s,%s WHERE
                       (SELECT coalesce(max(version),0) FROM aura_memory WHERE task_id=%s)=%s
                       RETURNING version""",
                    (self.task_id, expected + 1, event, Jsonb(data), self.task_id, expected))
                if not cur.fetchone():
                    raise Pause("Task ID already used or version changed. Inspect latest memory.")
                if guard:
                    guard()
        except psycopg.errors.UniqueViolation as exc:
            raise Pause("Concurrent update or duplicate action. Inspect latest memory.") from exc
        self.version = expected + 1


def evidence(view):
    data = asdict(view)
    del data["tick"]
    return data

# template-sync: shared
"""Project-local escalation for repeated failures. Only complete attempts can advance a case."""
from contextlib import closing, contextmanager
import json
from pathlib import Path
import sqlite3


class RetryBlocked(RuntimeError):
    def __init__(self, gate):
        self.gate = gate
        super().__init__(f"{gate['action']} after {gate['attempt']}: supply {', '.join(gate['required'])}")


def suite_scope(suite):
    """The transport and run ID never distinguish two attempts of the same test."""
    variant = getattr(suite, "retry_variant", None)
    return json.dumps(["pie", suite.entry, suite.name, variant], ensure_ascii=False, sort_keys=True)


def _required(count):
    if count < 2:
        return []
    checks = ["current", "upstream", "downstream"]
    if count >= 3:
        checks += ["cause", "new_plan"]
    return checks


class History:
    """Keep attempts and review evidence across sessions, independent of report pagination."""
    def __init__(self, folder=None):
        if folder is None:
            from . import runtime
            folder = runtime.output()
        self.path = Path(folder) / "retry-history.sqlite3"

    @contextmanager
    def _db(self):
        with closing(sqlite3.connect(self.path, timeout=0.3)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS attempts (
                seq INTEGER PRIMARY KEY, scope TEXT NOT NULL, attempt TEXT NOT NULL UNIQUE,
                fingerprint TEXT NOT NULL, failures INTEGER NOT NULL, evidence TEXT,
                recorded TEXT DEFAULT CURRENT_TIMESTAMP)""")
            db.execute("CREATE INDEX IF NOT EXISTS by_scope ON attempts(scope, seq)")
            yield db

    @staticmethod
    def _last(db, scope):
        return db.execute("""SELECT attempt, fingerprint, failures, evidence FROM attempts
                             WHERE scope=? ORDER BY seq DESC LIMIT 1""", (scope,)).fetchone()

    @staticmethod
    def _gate(row):
        if not row:
            return dict(action="start", blocked=False, failures=0, required=[])
        attempt, fingerprint, count, evidence = row
        needs = _required(count)
        action = ("verified" if not count else "diagnose" if count == 1 else
                  "reread" if count == 2 else "stop_and_replan")
        return dict(attempt=attempt, fingerprint=fingerprint, failures=count,
                    action=action, required=needs, blocked=bool(needs and not evidence))

    def check(self, scope):
        with self._db() as db:
            gate = self._gate(self._last(db, scope))
        if gate["blocked"]:
            from . import session
            session.invalidate()
            raise RetryBlocked(gate)
        return gate

    def review(self, attempt, **evidence):
        """Bind an explicit investigation to the latest failed attempt, never to future failures."""
        with self._db() as db:
            case = db.execute("SELECT scope FROM attempts WHERE attempt=?", (attempt,)).fetchone()
            if not case:
                raise ValueError("Unknown attempt")
            row = self._last(db, case[0])
            gate = self._gate(row)
            if gate["attempt"] != attempt or not gate["blocked"]:
                raise ValueError("Review the latest blocked attempt")
            if (set(evidence) != set(gate["required"]) or
                    any(not isinstance(v, str) or not v.strip() for v in evidence.values())):
                raise ValueError("Document " + ", ".join(gate["required"]))
            prior = db.execute("""SELECT evidence FROM attempts WHERE scope=? AND fingerprint=?
                                  AND evidence IS NOT NULL ORDER BY seq DESC LIMIT 1""",
                               (case[0], row[1])).fetchone()
            if gate["failures"] >= 3 and prior:
                old = json.loads(prior[0]).get("new_plan", "")
                if old.strip().casefold() == evidence["new_plan"].strip().casefold():
                    raise ValueError("Do not repeat the previous plan")
            db.execute("UPDATE attempts SET evidence=? WHERE attempt=?",
                       (json.dumps(evidence, ensure_ascii=False), attempt))
            return self._gate(self._last(db, case[0]))

    def record(self, scope, attempt, *, failure=None, verified=False, save=None):
        """Use a stable issue fingerprint, or verified=True after a complete successful recheck."""
        if (not all(isinstance(s, str) and s.strip() for s in (scope, attempt))
                or type(verified) is not bool or (failure is not None and verified)
                or (not verified and (not isinstance(failure, str) or not failure.strip()))):
            raise ValueError("Supply scope, unique attempt ID and one verified outcome")
        fingerprint = failure or ""
        with self._db() as db:
            old = db.execute("""SELECT attempt, fingerprint, failures, evidence, scope
                                FROM attempts WHERE attempt=?""", (attempt,)).fetchone()
            if old:
                if old[4] != scope or old[1] != fingerprint:
                    raise ValueError("Attempt ID already used for a different outcome")
                return self._gate(old[:4])
            previous = self._gate(self._last(db, scope))
            if previous["blocked"]:
                raise RetryBlocked(previous)
            count = 0
            if not verified:
                count = db.execute("""SELECT count(*) FROM attempts WHERE scope=? AND fingerprint=?
                    AND seq > (SELECT coalesce(max(seq),0) FROM attempts WHERE scope=? AND failures=0)""",
                                   (scope, fingerprint, scope)).fetchone()[0] + 1
            db.execute("INSERT INTO attempts(scope,attempt,fingerprint,failures) VALUES (?,?,?,?)",
                       (scope, attempt, fingerprint, count))
            gate = self._gate(self._last(db, scope))
            if save is not None:
                save(gate)
        if count >= 2:
            from . import session
            session.invalidate()
        return gate


def finish(history, scope, data, save, native=None):
    """Record exactly once at teardown. Never treat a cancelled, incomplete or suspect pass as recovery."""
    from . import diagnostics
    verdict = diagnostics.summarize(data, native)
    if data["status"] == "cancelled" or verdict["verdict"] == "review":
        save(data)
        return
    failure = verdict.get("error", {}).get("fingerprint")
    history.record(scope, data["scenario"], failure=failure, verified=verdict["verdict"] == "passed",
                   save=lambda gate: save(dict(data, retry=gate)))


@contextmanager
def attempt(scope, attempt_id, *, history=None):
    """Track one non-PIE investigation. Exceptions count, only explicit verification clears failures."""
    from . import diagnostics, editor_guard
    history = history or History()
    history.check(scope)
    result = {}
    try:
        yield result
    except (editor_guard.Busy, RetryBlocked):
        raise
    except Exception as exc:
        import traceback
        fingerprint = diagnostics._error(traceback.format_exc(), {})["fingerprint"]
        result["retry"] = history.record(scope, attempt_id, failure=fingerprint)
        raise
    else:
        if result.get("verified") is True and str(result.get("evidence") or "").strip():
            result["retry"] = history.record(scope, attempt_id, verified=True)

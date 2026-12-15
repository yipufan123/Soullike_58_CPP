# template-sync: shared
"""Explicit, process-local reuse for intermediate reads. Never supplies a delivery verdict."""
from collections import OrderedDict, defaultdict
from contextlib import contextmanager
from functools import wraps
import hashlib
import json
import os
from pathlib import Path
import sys
from time import monotonic, perf_counter_ns
from uuid import uuid4
from weakref import WeakSet

from . import sections

_sessions = WeakSet()


def _json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _root():
    return Path(__file__).resolve().parents[3]


def _editor():
    import unreal
    from . import runtime
    root = runtime.root()
    if root != _root() or not Path(runtime.__file__).resolve().is_relative_to(root):
        raise RuntimeError("Wrong editor project or tool import. Check the project and reload modules.")
    try:
        plugins = unreal.PluginBlueprintLibrary
        version = plugins.get_plugin_version("VibeUE")
        name = plugins.get_plugin_version_name("VibeUE")
        engine = unreal.SystemLibrary.get_engine_version()
        play = runtime.world(True)
        world = runtime.package(play if play else runtime.world())
        if version > 0 and name and engine and world:
            return (engine, version, name, world, bool(play), unreal.BlueprintService)
    except (AttributeError, RuntimeError, TypeError):
        pass
    return None  # No trusted plugin identity. Always return a fresh result.


def _intact(report, digest):
    try:
        return not report.is_symlink() and _hash(report.read_bytes()) == digest
    except OSError:
        return False


def page(kind, items, *, offset=0, limit=5, meter=None):
    """Measure pagination against the same matching rows, never against the entire project."""
    if type(offset) is not int or not 0 <= offset <= len(items) or type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("Expected a valid offset and a limit between 1 and 50")
    result = dict(total=len(items), items=items[offset:offset + limit])
    if offset + limit < len(items):
        result["next"] = offset + limit
    if meter is not None:
        meter._guard()
        full = meter._measure(dict(total=len(items), items=items))
        row = meter._record("page." + kind, full, meter._measure(result))
        row["matched"] = row.get("matched", 0) + len(items)
        row["shown"] = row.get("shown", 0) + len(result["items"])
    return result


def _timed(method):
    @wraps(method)
    def measured(self, *args, **kwargs):
        started = perf_counter_ns()
        result = method(self, *args, **kwargs)
        row = self._totals[method.__name__]
        elapsed = (perf_counter_ns() - started) / 1_000_000
        row["elapsed_ms"] = round(row.get("elapsed_ms", 0) + elapsed, 4)
        return result
    return measured


class Session:
    """Keep fingerprints, references and sizes, bounded to 64 queries in this process."""

    def __init__(self, *, count_tokens=None, high_risk=False):
        _sessions.add(self)
        self._owner = (os.getpid(), _root())
        self._scope = None
        self._entries = OrderedDict()
        self._count = count_tokens
        self._high_risk = high_risk
        self._started = monotonic()
        self._stack = []
        self._phases = {}
        self._totals = defaultdict(lambda: dict(calls=0, hits=0, full_bytes=0, returned_bytes=0))

    def clear(self):
        self._entries.clear()
        self._scope = None

    @contextmanager
    def phase(self, name):
        """Exclusive elapsed time, including failed attempts. Never include payloads."""
        if not isinstance(name, str) or not name.strip() or len(name) > 64:
            raise ValueError("Expected a short phase name")
        row = self._phases.setdefault(name, dict(calls=0, failures=0, seconds=0.0))
        row["calls"] += 1
        self._stack.append(0.0)
        start = monotonic()
        try:
            yield
        except BaseException:
            row["failures"] += 1
            raise
        finally:
            elapsed = monotonic() - start
            row["seconds"] += elapsed - self._stack.pop()
            if self._stack:
                self._stack[-1] += elapsed

    def timings(self):
        """Only completed spans. Gaps include external work, asynchronous jobs and idle time."""
        if self._stack:
            raise RuntimeError("Finish the current phase before measuring totals")
        wall = monotonic() - self._started
        counted = sum(r["seconds"] for r in self._phases.values())
        return dict(wall_ms=round(wall * 1000, 3), unclassified_ms=round((wall - counted) * 1000, 3),
                    phases={k: dict(calls=r["calls"], failures=r["failures"],
                                    elapsed_ms=round(r["seconds"] * 1000, 3))
                            for k, r in self._phases.items()})

    def _guard(self, editor=False):
        if self._owner != (os.getpid(), _root()):
            self.clear()
            raise RuntimeError("Project or process changed. Start a new session.")
        if editor or "unreal" in sys.modules:
            scope = _editor()
            if not scope or scope != self._scope:
                self.clear()
                self._scope = scope
            return scope is not None
        return True

    def _measure(self, value):
        text = _json(value)
        sizes = {"bytes": len(text.encode())}
        if self._count is not None:
            sizes["tokens"] = self._count(text)
        return sizes

    def _read(self, key, stamp, fetch, *, refresh, cacheable=True, max_age=None):
        cacheable = cacheable and not self._high_risk
        entry = self._entries.pop(key, None)
        hit = bool(cacheable and not refresh and entry and stamp == entry[0])
        expired = hit and max_age is not None and monotonic() - entry[3] >= max_age
        hit = hit and not expired
        if hit and entry[2]:
            hit = _intact(*entry[2])
        if hit:
            _, sizes, file, captured = entry
            answer = {"unchanged": file[0].name if file else True}
            returned = self._measure(answer)
        else:
            captured = monotonic()
            answer, report = fetch()
            returned = sizes = self._measure(answer)
            file = (report, _hash(report.read_bytes())) if report and cacheable else None
        if cacheable:
            self._entries[key] = (stamp, sizes, file, captured)
            if len(self._entries) > 64:
                self._entries.popitem(last=False)
        row = self._record(key[0], sizes, returned)
        reason = ("refreshes" if refresh else "uncacheable" if not cacheable else
                  "hits" if hit else "expired" if expired else "changed" if entry else "misses")
        row[reason] = row.get(reason, 0) + 1
        return answer

    def _record(self, kind, sizes, returned):
        row = self._totals[kind]
        row["calls"] += 1
        for unit, full in sizes.items():
            for field, value in (("full_", full), ("returned_", returned[unit])):
                row[field + unit] = row.get(field + unit, 0) + value
        return row

    def stats(self):
        """Compact JSON payload sizes only. Token counts require a supplied local counter."""
        result = {}
        for kind, totals in self._totals.items():
            row = result[kind] = totals.copy()
            if "matched" in row:
                row["omitted"] = row["matched"] - row["shown"]
            else:
                row["hit_percent"] = round(row["hits"] * 100 / row["calls"], 2)
            for unit in ("bytes", "tokens"):
                if "full_" + unit in row:
                    row["saved_" + unit] = row["full_" + unit] - row["returned_" + unit]
        return result

    def summary(self):
        """Aggregate reuse and pagination separately. Negative savings include response overhead."""
        result = {}
        for kind, row in self.stats().items():
            group = "pagination" if "matched" in row else "reuse"
            total = result.setdefault(group, {})
            for field, value in row.items():
                if field != "hit_percent" and not (group == "pagination" and field == "hits"):
                    total[field] = total.get(field, 0) + value
        for group, total in result.items():
            if group == "reuse":
                total["hit_percent"] = round(total["hits"] * 100 / total["calls"], 2)
            for unit in ("bytes", "tokens"):
                full = total.get("full_" + unit)
                if full:
                    total["saved_" + unit + "_percent"] = round(total["saved_" + unit] * 100 / full, 2)
        if self._phases and not self._stack:
            result["timing"] = self.timings()
        return result

    @_timed
    def document(self, path, *, refresh=False, **options):
        valid = self._guard()
        text = sections._document(path)
        key = ("document", str(path), tuple(sorted(options.items())))
        return self._read(key, sections.stamp(path, text, options),
                          lambda: ({"text": sections.select(text, **options)}, None),
                          refresh=refresh, cacheable=valid)

    @_timed
    def api(self, class_name, method, *, refresh=False):
        """Check live reflected metadata without invoking the requested Unreal method."""
        import unreal
        valid = self._guard(editor=True)
        if not all(k.isidentifier() and not k.startswith("_") for k in (class_name, method)):
            raise ValueError("Use public Unreal class and method names")
        cls = getattr(unreal, class_name)
        fn = getattr(cls, method)
        doc = (fn.__doc__ or "").strip()
        if not callable(fn) or not doc or "(" not in doc.splitlines()[0]:
            raise ValueError("Missing reflected signature. Use discover_python_class.")
        key = ("api", class_name, method)
        stamp = (cls, _hash(doc.encode()))
        return self._read(key, stamp, lambda: ({"signature": doc.splitlines()[0]}, None),
                          refresh=refresh, cacheable=valid)

    @_timed
    def graph(self, asset, graphs, *, grid=16, set_helpers=(), refresh=False,
              upstream=None, max_age=120):
        """Intermediate reads only. Recheck all source data including nested graphs on each call."""
        valid = self._guard(editor=True)
        from ..Blueprint import audit, brief
        if not Path(audit.__file__).resolve().is_relative_to(_root()):
            raise RuntimeError("Wrong project audit module")
        if not all(callable(getattr(audit, name, None)) for name in ("_collect", "_analyze")):
            self.clear()
            raise RuntimeError("Outdated audit module. Check project paths, reload audit while idle and start fresh.")
        if not isinstance(set_helpers, (list, tuple)) or not all(isinstance(s, str) for s in set_helpers):
            raise ValueError("Expected helper names")
        names = brief._names(graphs)
        helpers = tuple(sorted(set(set_helpers)))
        if type(max_age) is not int or not 0 <= max_age <= 3600:
            raise ValueError("Graph reuse lifetime must be 0 to 3600 seconds")
        if upstream is not None and (not isinstance(upstream, dict) or
                not all(isinstance(k, str) and k for k in upstream)):
            raise ValueError("Map upstream packages to graph names")
        inputs = tuple((path, tuple(brief._names(targets))) for path, targets in sorted((upstream or {}).items()))
        key = ("graph", asset, tuple(names), grid, helpers, inputs)
        # Counts, compile status and timestamps cannot identify a same-size rewire.
        try:
            raw = audit._collect(asset, names, True)
            sources = [raw] + [audit._collect(path, list(targets), True) for path, targets in inputs]
            valid = valid and max_age > 0 and all(group and all(
                g["compile_status"] == "UpToDate" and all("defaults" in n for n in g["nodes"].values())
                for g in group) for group in sources)
            stamp = (audit._collect, audit._analyze, audit.rules.inspect, _hash(_json(sources).encode()))
        except Exception:
            self._entries.pop(key, None)
            raise

        def analyze():
            result = audit._analyze(raw, grid, helpers)
            path = Path(result["report"])
            return dict(report=path.name, graphs=result["graphs"]), path

        return self._read(key, stamp, analyze, refresh=refresh, cacheable=valid, max_age=max_age)


_active = None


def invalidate():
    """Drop previous intermediate evidence after repeated failures, keeping session statistics."""
    for ctx in list(_sessions):
        ctx.clear()


@contextmanager
def phase(name):
    """Optional instrumentation for shared entry points in this interpreter."""
    if _active:
        with _active[1].phase(name):
            yield
    else:
        yield


def start(*, count_tokens=None, high_risk=False):
    """Begin a new task. Call get(handle) in later Python calls within this editor process."""
    global _active
    handle = uuid4().hex
    _active = (handle, Session(count_tokens=count_tokens, high_risk=high_risk))
    return handle


def get(handle):
    if not _active or _active[0] != handle:
        raise RuntimeError("Unknown or expired session. Start a new one and read fresh data.")
    return _active[1]


def finish(handle):
    global _active
    session = get(handle)
    result = session.stats()
    if session._phases:
        result["timing"] = session.timings()
    session.clear()
    _active = None
    return result

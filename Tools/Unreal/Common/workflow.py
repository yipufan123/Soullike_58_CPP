# template-sync: shared
"""Single-call editor reads and preflighted, ordered Blueprint edits. No acceptance shortcuts."""
from graphlib import TopologicalSorter
import hashlib
import json
from pathlib import Path
from uuid import uuid4

from . import editor_guard, session


def _target(level):
    from . import runtime
    root = Path(__file__).resolve().parents[3]
    if runtime.root() != root or not Path(runtime.__file__).resolve().is_relative_to(root):
        raise RuntimeError("Wrong project or adapter")
    world = runtime.world()
    if not world or runtime.world(True) or not level or runtime.package(world) != level:
        raise RuntimeError("Check editor map and PIE state")
    return world


def _store(name, data):
    from . import runtime
    runtime.write(runtime.output() / name, data)


def _json(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def read_batch(level, readers, *, actors=True, limit=5):
    """Run trusted, read-only callbacks with a single ephemeral actor tuple. Each returns JSON rows."""
    if not isinstance(readers, dict) or not readers or any(
            not isinstance(k, str) or not k.strip() or not callable(fn) for k, fn in readers.items()):
        raise ValueError("Map unique check names to readers")
    if type(limit) is not int or not 0 <= limit <= 50:
        raise ValueError("Choose 0 to 50 preview rows")
    with session.phase("read"):
        world = _target(level)
        scene = ()
        if actors:
            import unreal
            scene = tuple(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors())
        data = {}
        for key, reader in readers.items():
            rows = reader(scene)
            if not isinstance(rows, (list, tuple)):
                raise ValueError("Return a list of JSON rows for " + key)
            data[key] = json.loads(_json(rows))
            if _target(level) != world:
                raise RuntimeError("World changed during read")
        name = "reads-" + uuid4().hex + ".json"
        _store(name, dict(level=level, results=data))
        return dict(report=name, actor_count=len(scene) if actors else None,
                    checks={k: dict(total=len(rows), sample=rows[:limit]) for k, rows in data.items()})


def order(paths, edges, *, after=None):
    """Order only explicitly selected packages. Never silently break dependency cycles."""
    if not isinstance(paths, (list, tuple)) or not paths or any(
            not isinstance(p, str) or not p.startswith("/") or "." in p or p.endswith("/") for p in paths):
        raise ValueError("Use full package paths")
    graph = {p: set() for p in sorted(set(paths))}
    if len({p.casefold() for p in graph}) != len(graph):
        raise ValueError("Ambiguous package spelling")
    for row in edges:
        if row["relation"] != "depends_on":
            continue
        asset, target = row["asset"], row["target"]
        if asset in graph and target in graph and target != asset:
            graph[asset].add(target)
    for asset, dependencies in (after if after is not None else {}).items():
        if (asset not in graph or not isinstance(dependencies, (list, tuple))
                or not set(dependencies) <= graph.keys()):
            raise ValueError("Explicit prerequisites must be selected packages")
        graph[asset].update(dependencies)
    stable = {p: sorted(deps) for p, deps in graph.items()}
    return dict(order=list(TopologicalSorter(stable).static_order()), prerequisites=stable)


def _clean(allowed=None):
    import unreal
    api = unreal.EditorLoadingAndSavingUtils
    dirty = [p.get_name() for p in (*api.get_dirty_map_packages(), *api.get_dirty_content_packages())
             if p.get_name() != allowed]
    if dirty:
        raise RuntimeError("Unsaved packages require review: " + ", ".join(dirty[:5]))


def _stamp(inspect, path):
    # Each project defines its intended edits AND the current field/graph evidence.
    value = inspect(path)
    if not isinstance(value, dict) or not all(
            isinstance(value.get(k), dict) and value[k] for k in ("before", "intent")):
        raise ValueError("Supply current evidence and edit intent for " + path)
    return hashlib.sha256(_json(value).encode("utf8")).hexdigest()


def preview(level, paths, inspect, *, after=None):
    """Read the selected existing packages only. No changes, implicit expansion or acceptance."""
    from ..Blueprint import dependencies
    with session.phase("preview"):
        _target(level)
        _clean()
        selected = order(paths, [])["order"]
        index = dependencies.live({p: [] for p in selected})
        plan = order(selected, index.edges(), after=after)
        plan.update(level=level, stamps={p: _stamp(inspect, p) for p in plan["order"]})
        _target(level)
        _clean()
        return plan


def apply(plan, owner, inspect, *, change, compile_asset, save, verify, after=None):
    """One guarded call. Each project adapter must explicitly confirm each operation."""
    level = plan["level"]
    stages = (("change", change), ("compile", compile_asset), ("save", save), ("readback", verify))
    if not all(callable(fn) for _, fn in stages):
        raise TypeError("All four per-package operations are required")
    with editor_guard.edit("ordered blueprint edits", owner):
        fresh = preview(level, plan["order"], inspect, after=after)
        if fresh != plan:
            raise RuntimeError("Stale preview. Recheck changes, dependencies and map")
        name = "edits-" + uuid4().hex + ".json"
        record = dict(plan=fresh, completed=[], status="in_progress")
        _store(name, record)
        try:
            for index, path in enumerate(fresh["order"]):
                record["current"] = [path, "recheck"]
                _target(level)
                _clean()
                if index and _stamp(inspect, path) != fresh["stamps"][path]:
                    raise RuntimeError("Target changed after earlier edits: " + path)
                for stage, operation in stages:
                    record["current"] = [path, stage]
                    with session.phase(stage):
                        if operation(path) is not True:
                            raise RuntimeError("Missing explicit confirmation")
                        _target(level)
                        _clean(path if stage in ("change", "compile") else None)
                    record["completed"].append([path, stage])
                _store(name, record)
        except Exception as exc:
            record["status"] = "stopped"
            record["error_type"] = type(exc).__name__
            _store(name, record)
            raise RuntimeError(f"Batch stopped at {path}, see {name}: {exc}") from exc
        record.pop("current")
        record["status"] = "completed"
        _store(name, record)
        return dict(report=name, order=fresh["order"])

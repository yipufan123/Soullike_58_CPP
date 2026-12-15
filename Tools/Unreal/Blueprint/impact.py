# template-sync: shared
"""Plan checks from explicit changes, known callers and reverse package edges. Never run PIE."""
from collections import defaultdict, deque
from datetime import datetime, timezone
import re

from . import coverage, dependencies
from ..Common import diagnostics
from ..Validation.connections import need


def _changes(changes):
    need(isinstance(changes, dict) and changes, "Supply changed packages and their graph names")
    for asset, names in changes.items():
        need(isinstance(asset, str) and asset.startswith("/") and "." not in asset and
             isinstance(names, (list, tuple)) and all(isinstance(n, str) and n.strip() for n in names),
             "Use package paths and lists of graph names")
    return {k: list(dict.fromkeys(v)) for k, v in changes.items()}


def _callers(changes, row):
    for asset, names in changes.items():
        if not any(dependencies._name(n) == dependencies._name(row["target"]) for n in names):
            continue
        owner = row.get("owner", "").strip("'").split("'")[-1].split(".")[0]
        # Only a full declaring package proves ownership. Ambiguous overrides need review.
        yield asset, row["relation"] == "call" and owner == asset


def plan(changes, index, routes, suites, *, terminals=(), dynamic=False):
    """Route each consumer once. Unknowns or incomplete evidence select the full suite catalog."""
    changes = _changes(changes)
    need(isinstance(suites, (list, tuple)) and suites and len(set(suites)) == len(suites)
         and all(isinstance(s, str) and s for s in suites), "Supply distinct suite keys")
    need(isinstance(routes, dict) and all(isinstance(v, (list, tuple)) and v
         and set(v) <= set(suites) for v in routes.values()), "Unknown or empty route")
    need(not isinstance(terminals, str) and not set(terminals).intersection(routes),
         "Only declared leaf consumers may end traversal")
    fallback = ["dynamic"] if dynamic else []
    consumers = defaultdict(set)
    callers = []
    for row in index.edges():
        src, dst = row["asset"], row["target"]
        if row["relation"] == "referenced_by":
            consumers[src].add(dst)
        elif row["relation"] == "depends_on":
            consumers[dst].add(src)
        else:
            for callee, exact in _callers(changes, row):
                callers.append(dict(callee=callee, asset=src, graph=row["graph"],
                                    node=row["node"], confirmed=exact))
                consumers[callee].add(src)
                if not exact:
                    fallback.append("ambiguous_call:" + src + "." + row["graph"])
    for asset, names in changes.items():
        for graph in names:
            if (asset, graph) not in index.graphs:
                fallback.append("missing_graph:" + asset + "." + graph)

    pending = deque(changes)
    via = dict.fromkeys(changes)
    reasons = defaultdict(list)
    leaves = set()
    while pending:
        asset = pending.popleft()
        if asset not in routes:
            fallback.append("unmapped:" + asset)
        if asset not in index.packages:
            fallback.append("missing_package:" + asset)
        for suite in routes.get(asset, ()):
            reasons[suite].append(asset)
        for ref in sorted(consumers[asset]):
            if ref in via:
                continue
            if ref in terminals:
                leaves.add(ref)
                continue
            pending.append(ref)
            via[ref] = asset
    selected = [s for s in suites if fallback or s in reasons]
    requirements = {"graph:" + a: "graph" for a, graphs in changes.items() if graphs}
    requirements.update(preflight="check", scope="manual")
    if fallback:
        requirements["coverage"] = "manual"
    result = dict(changes=changes, via=via, terminals=sorted(leaves), callers=callers,
                since=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
                reasons=dict(reasons), fallback=sorted(set(fallback)), suites=selected,
                checks=requirements)
    return coverage.assess(result, suites)


def live(changes, routes, suites, *, terminals=(), dynamic=False, callers=None, max_packages=48):
    """Read named callers and follow mapped consumers. Never convert a read error into a narrow plan."""
    changes = _changes(changes)
    requests = changes.copy()
    if callers is not None:
        for asset, names in _changes(callers).items():
            requests[asset] = list(dict.fromkeys(requests.get(asset, []) + names))
    index = dependencies.live(requests, follow=routes, max_packages=max_packages)
    return plan(changes, index, routes, suites, terminals=terminals, dynamic=dynamic)


def merge(*plans, mandatory=()):
    """Union original and final obligations, including project-specific required suites."""
    need(plans and isinstance(mandatory, (list, tuple)), "Supply plans and explicit extra suites")
    suites = list(dict.fromkeys([s for p in plans for s in p["suites"]] + list(mandatory)))
    checks = {}
    for plan_item in plans:
        for key, kind in plan_item["checks"].items():
            need(checks.setdefault(key, kind) == kind, "Conflicting check types")
    return dict(suites=suites, checks=checks, since=min(p["since"] for p in plans),
                **coverage.combine(plans, suites),
                fallback=sorted({r for p in plans for r in p["fallback"]}))


def accept(selection, checks, jobs, names, folder):
    """Bind each required suite to a distinct fresh whole-job ID. Never skip missing evidence."""
    suites = selection["suites"]
    need(set(selection.get("required_suites", ())) <= set(suites), "Required suite removed")
    need(suites and set(jobs) <= set(suites) <= set(names) and
         len(set(jobs.values())) == len(jobs) and all(names[s] for s in suites),
         "Supply distinct job IDs and known suite names")
    required = selection["checks"].copy()
    need(set(checks) <= set(required), "Unexpected check evidence")
    evidence = checks.copy()
    for suite in suites:
        sid = jobs.get(suite)
        key = sid or "missing:" + suite
        need(key not in required, "Duplicate check")
        required[key] = "scenario"
        if not sid:
            continue
        need(re.fullmatch(r"(?:job-)?\d{8}T\d{6}Z-[a-zA-Z0-9]+", sid) and
             sid.removeprefix("job-").split("-")[0] >= selection["since"], "Invalid or stale job ID")
        result = diagnostics.read(sid, folder)
        need(result.get("name") == names[suite], "Wrong suite for " + suite)
        evidence[key] = result
    verdict = diagnostics.acceptance(required, evidence)
    verdict["coverage"] = coverage.audit(selection, jobs, checks, verdict)
    return verdict

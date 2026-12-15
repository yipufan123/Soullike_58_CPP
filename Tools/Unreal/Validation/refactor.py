# template-sync: shared
"""Read-only event planning and acceptance of declared Blueprint changes."""
import json
from collections import Counter, defaultdict, deque

from . import connections as c

EVENTS = {"K2Node_Event", "K2Node_CustomEvent"}


def plan(snapshot, groups=None):
    """Each selected event belongs to one group. Keep shared and unselected logic outside."""
    nodes, links = c.index(snapshot)
    events = {key for key, n in nodes.items() if n["kind"] in EVENTS}
    if groups is None:
        groups = {k: [k] for k in sorted(events)}
    c.need(isinstance(groups, dict) and groups, "No event groups")
    selected = set()
    roots = {}
    for name, ids in groups.items():
        c.need(isinstance(name, str) and name and isinstance(ids, (list, tuple)) and ids,
               "Pass group names with nonempty lists of event GUIDs")
        keys = [c.guid(i) for i in ids]
        c.need(set(keys) <= events and not selected.intersection(keys) and len(keys) == len(set(keys)),
               f"Missing, repeated or non-event entry: {name}")
        roots[name] = keys
        selected.update(keys)
    children, sources, neighbors = (defaultdict(set) for _ in range(3))
    pure = {k for k, n in nodes.items()
            if all(t != "exec" for side in ("inputs", "outputs") for t in n[side].values())}
    for a, out, b, inp in links:
        left, right = nodes[a]["outputs"][out], nodes[b]["inputs"][inp]
        c.need(left and right and left != "unknown" and right != "unknown", "Pin type unavailable")
        if "exec" in (left, right):
            children[a].add(b)
        elif a in pure:
            sources[b].add(a)
        neighbors[a].add(b)
        neighbors[b].add(a)

    def walk(seeds, edges):
        reached, queue = set(seeds), deque(seeds)
        while queue:
            for child in edges[queue.popleft()] - reached - events:
                reached.add(child)
                queue.append(child)
        return reached

    owners = defaultdict(set)
    for name, starts in list(roots.items()) + [(None, events - selected)]:
        for k in walk(walk(starts, children), sources) - events:
            owners[k].add(name)
    shared = {k for k, names in owners.items() if len(names) > 1}
    assignments = {k: next(iter(v)) for k, v in owners.items() if len(v) == 1 and None not in v}
    groups_out = {}
    for name, starts in roots.items():
        members = {k for k, owner in assignments.items() if owner == name}
        boundary = [list(edge) for edge in links if (edge[0] in members) != (edge[2] in members)]
        groups_out[name] = dict(events=starts, nodes=sorted(members), boundary=boundary)
    # Report disconnected components separately. A single adjacent label is a hint only.
    missing = set(nodes) - events - owners.keys()
    components = []
    while missing:
        part = {min(missing)}
        queue = deque(part)
        while queue:
            for k in (neighbors[queue.popleft()] & missing) - part:
                part.add(k)
                queue.append(k)
        missing.difference_update(part)
        adjacent = set().union(*(neighbors[k] for k in part)) - part
        hints = {assignments[k] for k in adjacent if k in assignments}
        hints.update(name for name, entries in roots.items() if adjacent.intersection(entries))
        components.append(dict(nodes=sorted(part), adjacent_groups=sorted(hints)))
    return dict(groups=groups_out, shared=sorted(shared), unassigned=components,
                outside=sorted(set(nodes) - assignments.keys()))


def _findings(report, root, scope, check_compile):
    graphs = report.get("graphs", [report])
    problems = []
    findings = []
    for g in graphs:
        if g["graph"] not in scope | {root}:
            continue
        if check_compile and g.get("compile_status") != "UpToDate":
            problems.append(dict(rule="compile_status", graph=g["graph"], value=g.get("compile_status")))
        if not isinstance(g.get("findings"), list):
            problems.append(dict(rule="missing_audit", graph=g["graph"]))
            continue
        for f in g["findings"]:
            findings.append(dict(f, graph=g["graph"]))
    return problems, findings


def _review(case):
    before, after = case["before"], case["after"]
    c.need(before.get("grid") == after.get("grid") and
           set(before.get("set_helpers", ())) == set(after.get("set_helpers", ())),
           "Audit settings differ")
    root = case.get("graph")
    diff = c.compare(before, after, root)
    root = diff["graph"]
    actual = c.topology(after, root)
    old = c.topology(before, root)
    expected = case.get("expect", {})
    c.need(set(expected) <= {"added", "removed", "structural_nodes", "required", "forbidden"},
           "Unknown expectation field")
    errors, review = [], []
    for side in ("added", "removed"):
        wanted = Counter(c.wire(w) for w in expected.get(side, ()))
        found = Counter(map(tuple, diff["logical"][side]))
        if wanted != found:
            errors.append(dict(rule="unexpected_" + side, delta=c.delta(wanted, found)))
    accepted = {c.guid(k) for k in expected.get("structural_nodes", ())}
    if accepted != set(diff["structural_nodes"]):
        errors.append(dict(rule="structural_nodes", expected=sorted(accepted), actual=diff["structural_nodes"]))
    missing = Counter(c.wire(w) for w in expected.get("required", ())) - actual["logical"]
    forbidden = {c.wire(w) for w in expected.get("forbidden", ())} & actual["logical"].keys()
    if missing:
        errors.append(dict(rule="missing_required", wires=sorted(missing.elements())))
    if forbidden:
        errors.append(dict(rule="forbidden", wires=sorted(forbidden)))

    base_errors, prior = _findings(before, root, set(old["locations"].values()), False)
    status_errors, current = _findings(after, root, set(actual["locations"].values()), True)
    errors.extend(base_errors + status_errors)
    counts = Counter(json.dumps(f, sort_keys=True) for f in prior)
    existing = []
    for f in current:
        fingerprint = json.dumps(f, sort_keys=True)
        if counts[fingerprint]:
            existing.append(f)
            counts[fingerprint] -= 1
        elif f["level"] == "error" or f["rule"] in ("branch_lanes", "unknown_pin"):
            errors.append(f)
        else:
            review.append(f)
    for key, fields in diff["changed_nodes"].items():
        if "title" in fields and key in actual["body"]:
            review.append(dict(rule="title_changed", nodes=[key]))
    if any("defaults" not in n for top in (old, actual) for n in top["body"].values()):
        review.append(dict(rule="defaults_not_captured"))
    return dict(asset=diff["asset"], graph=root, passed=not errors, errors=errors,
                review=review, existing=existing, diff=diff)


def verify_batch(cases):
    """Evaluate each named case independently, including malformed/incomplete reports."""
    c.need(isinstance(cases, dict) and cases, "Pass named cases")
    result = {}
    for name, case in cases.items():
        try:
            c.need(isinstance(case, dict) and set(case) <= {"before", "after", "expect", "graph"},
                   "Unknown case field")
            result[name] = _review(case)
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            result[name] = dict(passed=False, errors=[dict(rule="invalid_snapshot", detail=str(exc))])
    return dict(passed=all(x["passed"] for x in result.values()),
                requires_review=any(x.get("review") or x.get("existing") for x in result.values()),
                results=result)

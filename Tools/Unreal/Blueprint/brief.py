# template-sync: shared
"""Batch read-only graph audits. Keep full evidence on disk, page details by graph or GUID."""
import json
from pathlib import Path
import re
from uuid import uuid4

from ..Validation import refactor
from ..Validation.connections import need


def _names(names):
    need(isinstance(names, (list, tuple)) and names and
         all(isinstance(n, str) and n.strip() for n in names), "Pass nonempty graph names")
    return list(dict.fromkeys(names))


def _options(graphs, expect):
    names = _names(graphs)
    need(isinstance(expect, dict) and set(expect) <= set(names)
         and all(isinstance(v, dict) for v in expect.values()), "Expectations must use requested graphs")
    return names


def check(before, after, graphs, expect=None):
    """Full offline verdict, one case per requested root. No editor required."""
    expect = {} if expect is None else expect
    names = _options(graphs, expect)
    return refactor.verify_batch({
        name: dict(before=before, after=after, graph=name, expect=expect.get(name, {}))
        for name in names
    })


def _page(items, offset, limit):
    need(type(limit) is int and 1 <= limit <= 50 and
         type(offset) is int and 0 <= offset <= len(items), "Invalid limit or offset")
    end = offset + limit
    data = dict(total=len(items), items=items[offset:end])
    if end < len(items):
        data["next"] = end
    return data


def _sample(entry):
    # A single error can contain thousands of endpoints. Page them separately.
    row = {key: str(entry[key])[:160] for key in ("rule", "graph", "value", "detail") if key in entry}
    if entry.get("nodes"):
        row["nodes"] = entry["nodes"][:2]
    return row


def summary(verdict, limit=5, offset=0):
    """Keep verdicts and counts independent of paging. Omit unchanged graphs and old findings."""
    need(type(limit) is int and 1 <= limit <= 50, "Invalid limit")
    results = verdict["results"]
    out = dict(passed=verdict["passed"], requires_review=verdict["requires_review"],
               checked=len(results), errors=0, review=0, existing=0)
    examples = []
    for group in ("errors", "review", "existing"):
        for name, result in results.items():
            issues = result.get(group, [])
            out[group] += len(issues)
            if group != "existing":
                examples.extend(dict(_sample(f), root=name, group=group) for f in issues)
    page = _page(examples, offset, limit)
    if examples:
        out["issues"] = page
    for name, result in results.items():
        diff = result.get("diff")
        if not diff:
            out.setdefault("incomplete", []).append(name)
            continue
        changes = {key: len(diff[key]) for key in
                   ("added_nodes", "removed_nodes", "changed_nodes", "structural_nodes") if diff[key]}
        for kind in ("logical", "raw"):
            for side in ("added", "removed"):
                wires = diff[kind][side]
                if wires:
                    changes[kind + "." + side] = len(wires)
        if changes:
            out.setdefault("changes", {})[name] = changes
    return out


def _load(report):
    if isinstance(report, dict):
        return report
    from ..Common.runtime import output
    folder = output().resolve()
    path = folder / report
    need(path.parent == folder and re.fullmatch(r"(graphs|review)-[\w-]+\.json", path.name)
         and not path.is_symlink() and path.resolve().parent == folder,
         "Expected a local audit or review report")
    return json.loads(path.read_text(encoding="utf-8"))


def detail(report, graph, group="nodes", *, node=None, offset=0, limit=8):
    """Page graph nodes, findings, wires, review groups or one node with incident wires."""
    data = _load(report)
    if "results" in data:
        case = data["results"][graph]
        need(node is None, "Use the graph report for node details")
        if group in ("errors", "review", "existing"):
            items = case.get(group, [])
        elif group in ("logical.added", "logical.removed", "raw.added", "raw.removed"):
            kind, side = group.split(".")
            items = case["diff"][kind][side]
        else:
            need(group in ("added_nodes", "removed_nodes", "changed_nodes", "structural_nodes"),
                 "Unknown difference group")
            items = case["diff"][group]
            if group == "changed_nodes":
                items = list(items.items())
        return _page(items, offset, limit)
    matches = [g for g in data["graphs"] if g["graph"] == graph]
    need(len(matches) == 1, "Expected one matching graph")
    current = matches[0]
    if node is not None:
        need(group == "nodes", "Use nodes for GUID lookup")
        key = str(node)
        wires = [w for w in current["wires"] if key in (str(w[0]), str(w[2]))]
        return dict(guid=key, node=current["nodes"][key], wires=_page(wires, offset, limit))
    need(group in ("nodes", "wires", "findings", "layout_issues"), "Unknown graph group")
    items = current[group]
    if group == "nodes":
        items = [dict(guid=k, title=n.get("title"), kind=n["kind"]) for k, n in items.items()]
    return _page(items, offset, limit)


def _capture(asset, names, grid, helpers):
    from .audit import audit
    return audit(asset, names, grid=grid, set_helpers=helpers, include_composites=True)


def _save(verdict):
    from ..Common.runtime import output, write
    path = output() / f"review-{uuid4().hex[:12]}.json"
    write(path, verdict)
    return path.name


def _one(asset, graphs, *, before=None, expect=None, grid=16, set_helpers=(), limit):
    expect = {} if expect is None else expect
    names = _options(graphs, expect)
    need(before is not None or not expect, "Expectations require a baseline")
    need(isinstance(set_helpers, (list, tuple)), "Pass a list of helper names")
    previous = _load(before) if before is not None else None
    capture = _capture(asset, names, grid, set_helpers)
    out = dict(report=Path(capture["report"]).name)
    current = _load(capture["report"])
    actual = {g["graph"] for g in current["graphs"]}
    need(set(names) <= actual and len(actual) == len(current["graphs"]) and
         all(g["asset"] == asset for g in current["graphs"]), "Incomplete or mismatched audit")
    if previous is not None:
        verdict = check(previous, current, names, expect)
        out["comparison"] = _save(verdict)
        out.update(summary(verdict, limit))
    else:
        out["baseline"] = False
        out["graphs"] = {g["name"]: {k: g[k] for k in ("nodes", "wires", "errors", "review")
                                      if g[k] or k in ("nodes", "wires")} for g in capture["graphs"]}
        out["errors"] = sum(g["errors"] for g in capture["graphs"])
        out["review"] = sum(g["review"] for g in capture["graphs"])
        out["requires_review"] = True
        out["passed"] = False if out["errors"] else None
    statuses = {g["graph"]: g.get("compile_status") for g in current["graphs"]
                if g.get("compile_status") != "UpToDate"}
    if statuses:
        out.update(passed=False, compile_issues=statuses)
    return out


def batch(requests, *, limit=5):
    """One read per asset in one editor call. Null passed means no baseline, never acceptance."""
    need(isinstance(requests, (list, tuple)) and requests, "Pass a list of requests")
    need(type(limit) is int and 1 <= limit <= 50, "Invalid limit")
    results = {}
    for request in requests:
        need(isinstance(request, dict), "Expected a request dictionary")
        asset = request.get("asset")
        need(isinstance(asset, str) and asset and asset not in results,
             "Combine graph names into one request per asset")
        try:
            results[asset] = _one(**request, limit=limit)
        except (ValueError, OSError, RuntimeError, KeyError, TypeError, AttributeError) as exc:
            results[asset] = dict(passed=False, failure=str(exc)[:240])
    return results

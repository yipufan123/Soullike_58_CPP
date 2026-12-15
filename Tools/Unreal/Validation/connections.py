# template-sync: shared
"""Read-only comparisons of audit snapshots, keyed by node GUID and directed pin."""
from collections import Counter, defaultdict, deque

KNOT = "K2Node_Knot"
BOX = "K2Node_Composite"
PORT = "K2Node_Tunnel"
COMMENT = "EdGraphNode_Comment"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def guid(value):
    need(type(value) in (str, int) and str(value).strip(), "Missing node ID")
    return str(value)


def wire(value):
    need(isinstance(value, (list, tuple)) and len(value) == 4, "Expected four wire fields")
    a, out, b, inp = value
    need(all(isinstance(p, str) and p for p in (out, inp)), "Missing pin name")
    return guid(a), out, guid(b), inp


def index(snapshot):
    """Validate one graph. Integers remain comparable after JSON object-key conversion."""
    raw = snapshot["nodes"]
    need(isinstance(raw, dict), "Expected nodes keyed by GUID")
    nodes = {guid(k): n for k, n in raw.items()}
    need(len(nodes) == len(raw), "Ambiguous node IDs")
    for key, n in nodes.items():
        need(isinstance(n.get("kind"), str) and n["kind"], f"Unknown node kind: {key}")
        for side in ("inputs", "outputs"):
            need(isinstance(n.get(side), dict), f"Missing {side} map: {key}")
    links = [wire(w) for w in snapshot["wires"]]
    for a, out, b, inp in links:
        need(a in nodes and b in nodes, f"Unknown endpoint: {a} -> {b}")
        need(out in nodes[a]["outputs"] and inp in nodes[b]["inputs"],
             f"Unknown or reversed pin: {a}.{out} -> {b}.{inp}")
    return nodes, links


def _scope(report, graph):
    graphs = report["graphs"] if "graphs" in report else [report]
    need(isinstance(graphs, list) and graphs, "Empty graph report")
    by_name = {g["graph"]: g for g in graphs}
    need(len(by_name) == len(graphs), "Duplicate graph name")
    if graph is None:
        need(len(graphs) == 1, "Specify a root graph for a multi-graph report")
        graph = graphs[0]["graph"]
    need(graph in by_name, f"Missing graph: {graph}")
    asset = by_name[graph]["asset"]
    need(isinstance(asset, str) and asset and graph, "Missing asset or graph")
    need(all(g["asset"] == asset for g in graphs), "Mixed assets in report")
    nodes, locations, links, bridges = {}, {}, [], []
    seen = set()
    pending = [(graph, None)]
    while pending:
        name, parent = pending.pop()
        need(name in by_name, f"Missing composite graph: {name}")
        need(name not in seen, f"Repeated or cyclic composite: {name}")
        seen.add(name)
        part, edges = index(by_name[name])
        need(not nodes.keys() & part.keys(), f"Duplicate GUID across graphs: {name}")
        nodes.update(part)
        locations.update(dict.fromkeys(part, name))
        links.extend(edges)
        for key, n in part.items():
            if n["kind"] == BOX:
                child = n.get("subgraph") or n.get("title", "").partition("\n")[0].strip()
                need(child, f"Composite needs a child name: {key}")
                pending.append((child, key))
        if parent is None:
            continue
        # Tunnel orientation is derived from pin direction, independent of editor language.
        boundary = [(k, n) for k, n in part.items() if n["kind"] == PORT]
        for side, opposite in (("inputs", "outputs"), ("outputs", "inputs")):
            for pin in nodes[parent][side]:
                matches = [k for k, n in boundary if pin in n[opposite]]
                need(len(matches) == 1, f"Missing or ambiguous tunnel: {name}.{pin}")
                inner = matches[0]
                bridges.append(((parent, side, pin), (inner, opposite, pin)) if side == "inputs"
                               else ((inner, opposite, pin), (parent, side, pin)))
    return asset, graph, nodes, locations, links, bridges


def _collapse(nodes, links, bridges, transparent):
    """Propagate endpoint multiplicities along the transparent pin DAG only."""
    onward, indegree = defaultdict(Counter), Counter()
    sources = defaultdict(Counter)
    def connect(start, end):
        onward[start][end] += 1
        indegree[end] += 1
        indegree.setdefault(start, 0)

    used = set()
    for a, out, b, inp in links:
        start, end = (a, "outputs", out), (b, "inputs", inp)
        connect(start, end)
        used.update((start, end))
    for left, right in bridges:
        if left in used or right in used:
            connect(left, right)
    for key in transparent:
        n = nodes[key]
        if n["kind"] != KNOT or not (n["inputs"] or n["outputs"]):
            continue
        need(len(n["inputs"]) == len(n["outputs"]) == 1, f"Ambiguous reroute: {key}")
        left = (key, "inputs", next(iter(n["inputs"])))
        right = (key, "outputs", next(iter(n["outputs"])))
        if left in used or right in used:
            # K2 can merge distinct execution paths (for example Completed and
            # Canceled) into a single exec knot. Data knots still need one source.
            if indegree[left] > 1:
                incoming = {(a, out) for a, out, b, inp in links if (b, inp) == (key, left[2])}
                need(n["inputs"][left[2]] == n["outputs"][right[2]] == "exec"
                     and len(incoming) == indegree[left] and sum(onward[right].values()) == 1
                     and all(nodes[a]["outputs"][pin] == "exec" for a, pin in incoming)
                     and all(nodes[b][side][pin] == "exec" for b, side, pin in onward[right]),
                     f"Missing or ambiguous reroute input: {key}")
            else:
                need(indegree[left] == 1, f"Missing or ambiguous reroute input: {key}")
            connect(left, right)
    for point in indegree:
        k, direction, pin = point
        if k in transparent:
            need(indegree[point] and onward[point], f"Dangling transparent endpoint: {point}")
        elif direction == "outputs":
            sources[point][(k, pin)] = 1
    queue = deque(p for p in indegree if not indegree[p])
    count, result = 0, Counter()
    while queue:
        point = queue.popleft()
        count += 1
        k, direction, pin = point
        if k not in transparent and direction == "inputs":
            for (start, out), times in sources[point].items():
                result[start, out, k, pin] += times
        for dest, multiplicity in onward[point].items():
            for origin, times in sources[point].items():
                sources[dest][origin] += times * multiplicity
                need(sources[dest][origin] <= len(links), "Ambiguous parallel routes")
            indegree[dest] -= multiplicity
            if not indegree[dest]:
                queue.append(dest)
    need(count == len(indegree), "Cycle in reroutes or tunnels")
    return result


def topology(report, graph=None):
    asset, root, nodes, places, links, bridges = _scope(report, graph)
    transparent = {k for k, n in nodes.items() if n["kind"] in (BOX, KNOT)
                   or (n["kind"] == PORT and places[k] != root)}
    endpoints = _collapse(nodes, links, bridges, transparent)
    body = {k: n for k, n in nodes.items() if k not in transparent and n["kind"] != COMMENT}
    return dict(asset=asset, graph=root, nodes=nodes, locations=places, body=body,
                raw=Counter(links), logical=endpoints)


def delta(old, new):
    return {"removed": [list(w) for w in sorted((old - new).elements())],
            "added": [list(w) for w in sorted((new - old).elements())]}


def compare(before, after, graph=None):
    """Compare one root and its reachable composites, not unrelated named graphs."""
    left, right = (topology(r, graph) for r in (before, after))
    need((left["asset"], left["graph"]) == (right["asset"], right["graph"]),
         "Different assets or graph names")
    a, b = left["nodes"], right["nodes"]
    changes = {}
    for k in sorted(a.keys() & b.keys()):
        fields = [f for f in ("kind", "title", "inputs", "outputs", "defaults", "x", "y")
                  if a[k].get(f) != b[k].get(f)]
        if left["locations"][k] != right["locations"][k]:
            fields.append("graph")
        if fields:
            changes[k] = fields
    body_a, body_b = left["body"], right["body"]
    structural = sorted((body_a.keys() ^ body_b.keys()) |
                        {k for k in body_a.keys() & body_b.keys()
                         if any(f in changes.get(k, ()) for f in ("kind", "inputs", "outputs", "defaults"))})
    return dict(asset=left["asset"], graph=left["graph"], added_nodes=sorted(b.keys()-a.keys()),
                removed_nodes=sorted(a.keys()-b.keys()), changed_nodes=changes,
                structural_nodes=structural, raw=delta(left["raw"], right["raw"]),
                logical=delta(left["logical"], right["logical"]),
                same_connections=left["logical"] == right["logical"],
                same_structure=left["logical"] == right["logical"] and not structural)

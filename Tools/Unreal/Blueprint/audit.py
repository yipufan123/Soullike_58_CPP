# template-sync: shared
"""Read-only VibeUE graph extraction. No graph writes, compilation or auto-layout."""
import hashlib
import json
from uuid import uuid4

import unreal

from ..Common.runtime import output, require_asset, write
from ..Validation import graph as rules


def snapshot(path, graph):
    require_asset(path)
    api = unreal.BlueprintService
    graphs = {g.graph_name: g for g in api.list_graphs(path)}
    if graph not in graphs:
        raise ValueError(f"Graph not found: {path} / {graph}")
    raw = api.get_nodes_in_graph(path, graph, include_pins=True)
    layout = {}
    if raw:
        result = api.analyze_graph_layout(path, graph)
        if not result or result[1]:
            raise RuntimeError(f"Layout unavailable: {path} / {graph}: {result}")
        layout = json.loads(result[0])
    boxes = {n["id"]: n for n in layout.get("nodes", [])}
    nodes = {}
    for n in raw:
        box = boxes.get(n.node_id, {})
        nodes[n.node_id] = dict(title=n.node_title, kind=n.node_type, x=n.pos_x, y=n.pos_y,
                                w=box.get("width"), h=box.get("height"),
                                inputs={p.pin_name: p.pin_type for p in n.pins if p.is_input},
                                outputs={p.pin_name: p.pin_type for p in n.pins if not p.is_input})
        item = nodes[n.node_id]
        if len(item["inputs"]) + len(item["outputs"]) != len(n.pins):
            raise ValueError(f"Duplicate pin name and direction on {n.node_id}")
        values = {p.pin_name: getattr(p, "default_value", None) for p in n.pins
                  if p.is_input and p.pin_type != "exec"}
        if all(value is not None for value in values.values()):
            item["defaults"] = {key: hashlib.sha256(str(value).encode()).hexdigest()
                                for key, value in values.items()}
    if len(nodes) != len(raw) or (not raw and graphs[graph].node_count):
        raise ValueError("Missing nodes or duplicate node GUIDs")
    wires = [(c.source_node_id, c.source_pin_name, c.target_node_id, c.target_pin_name)
             for c in api.get_connections(path, graph)]
    return dict(asset=path, graph=graph, kind=graphs[graph].graph_kind, nodes=nodes, wires=wires,
                compile_status=str(api.get_graph_summary(path, graph).compile_status),
                layout_issues=layout.get("issues", []))


def _collect(path, graphs, include_composites):
    if not graphs or isinstance(graphs, str):
        raise ValueError("Pass a nonempty list of graph names")
    results = []
    pending = list(dict.fromkeys(graphs))
    for name in pending:
        data = snapshot(path, name)
        results.append(data)
        if include_composites:
            for n in data["nodes"].values():
                if n["kind"] == "K2Node_Composite":
                    child = n["title"].partition("\n")[0].strip()
                    if child not in pending:
                        pending.append(child)
    return results


def _analyze(results, grid, set_helpers):
    for data in results:
        data["findings"] = rules.inspect(data, grid=grid, set_helper=data["graph"] in set_helpers)
    report = output() / f"graphs-{uuid4().hex[:10]}.json"
    write(report, dict(grid=grid, set_helpers=list(set_helpers), graphs=results))
    return dict(report=str(report), graphs=[dict(name=r["graph"], nodes=len(r["nodes"]),
                compile_status=r["compile_status"],
                wires=len(r["wires"]), errors=sum(f["level"] == "error" for f in r["findings"]),
                review=sum(f["level"] == "review" for f in r["findings"])) for r in results])


def audit(path, graphs, *, grid=16, set_helpers=(), include_composites=False):
    """Always collect, analyze and write a new report for baselines and delivery."""
    return _analyze(_collect(path, graphs, include_composites), grid, set_helpers)

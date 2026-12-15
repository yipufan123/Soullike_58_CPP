"""Offline graph checks. Geometry uses estimated node boxes, never inferred pin positions."""
import re
from collections import defaultdict
from itertools import combinations

SET = "K2Node_VariableSet"
BRANCH = "K2Node_IfThenElse"
KNOT = "K2Node_Knot"
COMMENT = "EdGraphNode_Comment"


def inspect(graph, *, grid=16, set_helper=False):
    if grid <= 0:
        raise ValueError("Grid must be positive")
    nodes = graph["nodes"]
    findings = []
    outgoing, uses = defaultdict(list), defaultdict(list)
    data, execution = [], set()

    def flag(rule, *ids, level="review", **values):
        findings.append(dict(rule=rule, level=level, nodes=list(ids), **values))

    comments = [k for k, n in nodes.items() if n["kind"] == COMMENT]
    body = [k for k in nodes if k not in comments]
    if graph["kind"].lower() in ("ubergraph", "eventgraph") and len(body) > 30:
        flag("event_size", level="error", count=len(body))
    if len(body) > 5 and not comments:
        flag("missing_comment_box")
    for k in comments:
        if not re.search("[一-鿿]", nodes[k]["title"]):
            flag("comment_language", k)
    for k in body:
        n = nodes[k]
        if n["kind"] in (BRANCH, SET, "K2Node_DynamicCast", "K2Node_ClassDynamicCast"):
            flag("verify_chinese_note", k)
        if not n["w"] or not n["h"]:
            flag("missing_bounds", k)

    for src, pin, dst, target in graph["wires"]:
        if src not in nodes or dst not in nodes:
            flag("missing_endpoint", src, dst, level="error")
            continue
        a, b = nodes[src], nodes[dst]
        left, right = a["outputs"].get(pin), b["inputs"].get(target)
        if not left or not right:
            flag("unknown_pin", src, dst, source=pin, target=target)
        if "exec" in (left, right):
            outgoing[src].append((pin, dst))
            execution.update((src, dst))
            if a["x"] > b["x"]:
                flag("backward_exec", src, dst, level="error", pin=pin)
        elif left or right:
            data.append((src, dst))
            uses[src, pin].append(dst)

    for (src, pin), targets in uses.items():
        if pin == "ReturnValue" and len(targets) > 1:
            flag("return_fanout", src, *targets, level="error")
        direct = {t for t in targets if nodes[t]["kind"] != KNOT}
        if len(direct) >= 4 and nodes[src]["kind"] != KNOT:
            flag("data_fanout", src, *sorted(direct), level="error", pin=pin)

    for src, links in outgoing.items():
        if nodes[src]["kind"] == BRANCH:
            arms = {p.lower(): t for p, t in links}
            yes, no = arms.get("then"), arms.get("else")
            if yes is not None and no is not None and nodes[yes]["y"] >= nodes[no]["y"]:
                flag("branch_lanes", src, yes, no)

    # Follow each non-branching execution segment. Count consecutive Sets separately
    # from Set alignment, which also applies across intervening calls.
    for start in body:
        if nodes[start]["kind"] != SET:
            continue
        seen, chain, aligned = set(), [], []
        k = start
        consecutive = True
        while k not in seen:
            seen.add(k)
            n = nodes[k]
            if n["kind"] == SET:
                aligned.append(k)
                if consecutive:
                    chain.append(k)
            elif n["kind"] != KNOT:
                consecutive = False
            if len(outgoing.get(k, [])) != 1 or n["kind"] == BRANCH:
                break
            k = outgoing[k][0][1]
        if len(chain) >= 5:
            if not set_helper or graph["kind"].lower() not in ("function", "macro"):
                flag("set_chain", *chain[:5], level="error")
        heights = [nodes[i]["y"] for i in aligned]
        if max(heights) - min(heights) > grid * 1.5:
            flag("set_alignment", *aligned, delta=max(heights) - min(heights))

    positions = defaultdict(list)
    for k in body:
        positions[nodes[k]["x"], nodes[k]["y"]].append(k)
    for group in positions.values():
        if len(group) > 1:
            flag("same_position", *group, level="error")
    for i, j in combinations(body, 2):
        a, b = nodes[i], nodes[j]
        if (a["x"], a["y"]) == (b["x"], b["y"]):
            continue
        if not all((a["w"], b["w"], a["h"], b["h"])):
            continue
        dx = max(a["x"] - b["x"] - b["w"], b["x"] - a["x"] - a["w"])
        dy = max(a["y"] - b["y"] - b["h"], b["y"] - a["y"] - a["h"])
        if max(dx, dy) < 2 * grid:
            flag("node_spacing", i, j, dx=dx, dy=dy)

    for src, dst in data:
        a, b = nodes[src], nodes[dst]
        low, high = sorted((a["x"], b["x"]))
        # X columns are an upper bound. Parallel branches may share columns.
        between = [k for k in execution if low < nodes[k]["x"] < high and nodes[k]["kind"] != KNOT]
        if len({nodes[k]["x"] for k in between}) > 3:
            flag("data_span", src, dst, between=sorted(between))
        if any(nodes[k]["kind"] == BRANCH for k in between):
            flag("data_cross_branch", src, dst)
        if dst in execution and src not in execution:
            if a["h"] and b["h"] and max(a["y"] - b["y"] - b["h"], b["y"] - a["y"] - a["h"]) < 2 * grid:
                flag("data_lane", src, dst)
            if a["kind"] == KNOT and abs(a["x"] - b["x"]) > grid:
                flag("reroute_alignment", src, dst)
        if a["h"] and b["h"] and high - low > grid and abs(a["y"] - b["y"]) > 3 * max(a["h"], b["h"]):
            flag("data_diagonal", src, dst)
    return findings

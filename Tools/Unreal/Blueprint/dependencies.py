# template-sync: shared
"""On-demand, direct Blueprint relationships. A snapshot is evidence for its named scope only."""
from pathlib import Path

from ..Common import session
from ..Validation.connections import guid, need


def _name(value):
    return "".join(str(value).casefold().replace("_", "").split())


def _call(kind):
    return (kind.startswith("K2Node_Call") or kind in
            {"K2Node_Message", "K2Node_MacroInstance", "K2Node_Composite", "K2Node_AsyncAction"})


def _field(value):
    return "" if value is None or str(value) == "None" else str(value).strip()


class Index:
    """One explicit read, never a promise that every reference or dynamic dispatch was found."""
    def __init__(self):
        self.graphs = []
        self.packages = []
        self._rows = []
        self._consumers = {}

    def _graph(self, asset, graph, nodes, details=None):
        need(asset and graph and (asset, graph) not in self.graphs, "Missing or duplicate graph")
        self.graphs.append((asset, graph))
        seen = set()
        for key, kind, title in nodes:
            key = guid(key)
            need(key not in seen, "Duplicate node identifier")
            seen.add(key)
            if not _call(kind):
                continue
            row = dict(asset=asset, graph=graph, node=key, kind=kind)
            info = details(key) if details and kind not in ("K2Node_Composite", "K2Node_MacroInstance") else None
            if info is not None:
                need(guid(info.node_id) == key, "Mismatched node details")
            name = _field(getattr(info, "function_name", None))
            if name:
                row.update(relation="call", target=name, owner=_field(getattr(info, "function_class", None)))
            else:
                row.update(relation="hint", target=title.partition("\n")[0].strip(),
                           reason="title_only" if not details else "unresolved_target")
            self._rows.append(row)

    def _packages(self, asset, registry, options):
        need(asset not in self.packages, "Duplicate package")
        if registry.is_loading_assets():
            raise RuntimeError("Wait for the asset registry to finish loading")
        for relation, read in (("depends_on", registry.get_dependencies),
                               ("referenced_by", registry.get_referencers)):
            values = read(asset, options)
            if values is None:
                raise RuntimeError(f"Package data unavailable for {asset} ({relation})")
            for package in sorted(set(map(str, values))):
                if relation == "referenced_by":
                    self._consumers.setdefault(asset, set()).add(package)
                self._rows.append(dict(relation=relation, asset=asset, target=package))
        self.packages.append(asset)

    def coverage(self):
        return dict(graphs=self.graphs.copy(), packages=self.packages.copy(),
                    counts={k: sum(r["relation"] == k for r in self._rows)
                            for k in ("call", "hint", "depends_on", "referenced_by")})

    def edges(self):
        """Iterate the complete snapshot without exposing mutable records to consumers."""
        for row in self._rows:
            yield row.copy()

    def find(self, query="", *, relation=None, asset=None, graph=None, owner=None,
             offset=0, limit=5, meter=None):
        """Filter outgoing edges by source. Search targets by name or package substring."""
        need(relation in (None, "call", "hint", "depends_on", "referenced_by"), "Unknown relation")
        filters = dict(relation=relation, asset=asset, graph=graph, owner=owner)
        needle = _name(query)
        rows = [r.copy() for r in self._rows if needle in _name(r["target"])
                and all(v is None or r.get(k) == v for k, v in filters.items())]
        return session.page("dependencies", rows, offset=offset, limit=limit, meter=meter)

    def callers(self, function, *, owner=None, offset=0, limit=5, meter=None):
        """Exact reflected names only. Supply the declaring class to disambiguate names."""
        need(isinstance(function, str) and function.strip(), "Specify a function")
        rows = [r.copy() for r in self._rows if r["relation"] == "call"
                and r["target"].casefold() == function.casefold() and (owner is None or owner == r["owner"])]
        return session.page("callers", rows, offset=offset, limit=limit, meter=meter)


def from_reports(*reports):
    """Offline navigation of parsed audit reports. Display names never prove a call."""
    index = Index()
    need(reports, "Expected at least one report")
    for report in reports:
        need(report.get("graphs"), "Missing graphs")
        for g in report["graphs"]:
            index._graph(g["asset"], g["graph"], ((key, n["kind"], n["title"])
                         for key, n in g["nodes"].items()))
    return index


def live(requests, *, packages=True, follow=(), max_packages=48):
    """Read named graphs and optionally follow consumers within a bounded allowlist."""
    import unreal
    from ..Common import runtime
    need(runtime.root() == Path(__file__).resolve().parents[3] and
         Path(runtime.__file__).resolve().is_relative_to(runtime.root()), "Check editor and tool paths")
    need(isinstance(requests, dict) and requests, "Map asset paths to graph names")
    need(isinstance(follow, (list, tuple, set, frozenset, dict)) and (packages or not follow)
         and type(max_packages) is int and max_packages > 0, "Invalid package traversal")
    api = unreal.BlueprintService
    index = Index()
    if packages:
        registry = unreal.AssetRegistryHelpers.get_asset_registry()
        options = unreal.AssetRegistryDependencyOptions(
            include_soft_package_references=True, include_hard_package_references=True,
            include_game_package_references=True, include_editor_only_package_references=True)
    for asset, names in requests.items():
        need(isinstance(names, (list, tuple)) and (names or packages)
             and all(isinstance(n, str) and n for n in names), "Expected graph names")
        runtime.require_asset(asset)
        if packages:
            index._packages(asset, registry, options)
        if not names:
            continue
        known = {g.graph_name: g for g in api.list_graphs(asset)}
        for graph in dict.fromkeys(names):
            need(graph in known, f"Unknown graph: {graph}")
            raw = api.get_nodes_in_graph(asset, graph, include_pins=False)
            need(raw is not None and (raw or not known[graph].node_count), f"Unavailable graph: {graph}")
            index._graph(asset, graph, ((n.node_id, n.node_type, n.node_title) for n in raw),
                         lambda key: api.get_node_details(asset, graph, key))
    if follow:
        allowed = set(follow)
        # New reference rows extend the same queue. Missing coverage stays explicit at the cap.
        pending = list(index.packages)
        for asset in pending:
            if len(index.packages) >= max_packages:
                break
            for ref in sorted(index._consumers.get(asset, ())):
                if ref in allowed and ref not in index.packages:
                    runtime.require_asset(ref)
                    index._packages(ref, registry, options)
                    pending.append(ref)
                    if len(index.packages) >= max_packages:
                        break
    return index

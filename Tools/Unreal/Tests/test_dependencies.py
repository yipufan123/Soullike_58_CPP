# template-sync: shared
"""Keep directed call evidence, package relationships and display titles distinct."""
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from Tools.Unreal import Common
from Tools.Unreal.Blueprint import dependencies as dep


def node(key, title="Open Door", kind="K2Node_CallFunction"):
    return Obj(node_id=key, node_title=title, node_type=kind)


class Dependencies(unittest.TestCase):
    def setUp(self):
        self.nodes = [node("a"), node("b"), node("c", "Inside", "K2Node_Composite"),
                      node("d", "Open Door", "K2Node_VariableGet"), node("e", "Unknown")]
        self.busy = False
        self.options = None
        self.called = []
        self.root = Path(__file__).resolve().parents[3]
        self.runtime = Obj(root=lambda: self.root, __file__=__file__, require_asset=self.called.append)
        self.registry = Obj(is_loading_assets=lambda: self.busy, get_dependencies=self.outgoing,
                            get_referencers=lambda a, o: ["Ref", "Ref"])
        self.api = Obj(list_graphs=lambda a: [Obj(graph_name="Run", node_count=5)],
                       get_nodes_in_graph=lambda a, g, include_pins: self.nodes,
                       get_node_details=lambda a, g, k: None if k == "e" else
                       Obj(node_id=k, function_name="OpenDoor", function_class="First" if k == "a" else "Second"))
        ue = Obj(BlueprintService=self.api, AssetRegistryHelpers=Obj(get_asset_registry=lambda: self.registry),
                 AssetRegistryDependencyOptions=Obj)
        self.enterContext(patch.dict(sys.modules, unreal=ue))
        self.enterContext(patch.object(Common, "runtime", self.runtime, create=True))

    def outgoing(self, asset, options):
        self.options = options
        return ["Child", "Other"]

    def test_callers_and_exact_class(self):
        index = dep.live({"Example": ["Run", "Run"], "Another": ["Run"]}, packages=False)
        self.assertEqual(index.callers("OpenDoor")["total"], 4)
        calls = index.callers("opendoor", owner="First")
        self.assertEqual([r["asset"] for r in calls["items"]], ["Example", "Another"])
        self.assertEqual(index.callers("Open")["total"], 0)
        self.assertEqual(index.find(relation="call", asset="Example", graph="Run")["total"], 2)
        self.assertEqual(index.find("inside", relation="hint")["total"], 2)
        self.assertEqual(index.find("unknown", relation="hint")["total"], 2)
        self.assertEqual(index.coverage()["packages"], [])
        self.assertEqual(self.called, ["Example", "Another"])

    def test_registry_direction_and_scope(self):
        index = dep.live({"Example": []})
        self.assertEqual(index.find(relation="depends_on")["total"], 2)
        self.assertEqual(index.find(relation="referenced_by")["items"][0]["target"], "Ref")
        self.assertEqual(index.callers("Ref")["total"], 0)
        self.assertTrue(self.options.include_hard_package_references)
        self.assertTrue(self.options.include_soft_package_references)
        self.assertEqual(index.coverage()["graphs"], [])
        self.assertEqual(index.coverage()["packages"], ["Example"])

    def test_follow_only_whitelisted_consumers_and_stop_at_cap(self):
        self.registry.get_referencers = lambda a, o: {"A": ["B", "Other"], "B": ["C"], "C": ["A"]}[a]
        index = dep.live({"A": []}, follow=["A", "B", "C"], max_packages=2)
        self.assertEqual(index.packages, ["A", "B"])
        self.assertEqual(index.find(relation="referenced_by", asset="B")["items"][0]["target"], "C")
        self.assertEqual(dep.live({"A": []}, follow=["A", "B", "C"]).packages, ["A", "B", "C"])
        self.assertNotIn("Other", self.called)

    def test_invalid_data_does_not_mean_no_dependencies(self):
        self.busy = True
        with self.assertRaises(RuntimeError):
            dep.live({"Example": []})
        self.busy = False
        self.registry.get_referencers = lambda a, o: None
        with self.assertRaises(RuntimeError):
            dep.live({"Example": []})
        for names in ([], ["Missing"], "Run"):
            with self.assertRaises(ValueError):
                dep.live({"Example": names}, packages=False)
        self.api.get_node_details = lambda a, g, k: Obj(node_id="wrong")
        with self.assertRaises(ValueError):
            dep.live({"Example": ["Run"]}, packages=False)
        self.runtime.root = lambda: Path("Other")
        with self.assertRaises(ValueError):
            dep.live({"Example": []})

    def test_titles_are_only_hints(self):
        report = dict(graphs=[dict(asset="Example", graph="Run", nodes={
            "n": dict(kind="K2Node_CallFunction", title="Open Door\nTarget")})])
        index = dep.from_reports(report)
        self.assertEqual(index.find("OpenDoor")["items"][0]["relation"], "hint")
        self.assertEqual(index.callers("OpenDoor")["total"], 0)
        with self.assertRaises(ValueError):
            dep.from_reports(report, report)

    def test_pagination_and_copy(self):
        index = dep.live({"Example": ["Run"]})
        first = index.find(limit=2)
        self.assertEqual(first["next"], 2)
        first["items"][0]["target"] = "Changed"
        self.assertNotEqual(index.find()["items"][0]["target"], "Changed")
        self.assertEqual(index.find(offset=2)["total"], first["total"])
        with self.assertRaises(ValueError):
            index.find(relation="typo")
        with self.assertRaises(ValueError):
            index.find(limit=0)


if __name__ == "__main__":
    unittest.main()

# template-sync: shared
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import patch

from Tools.Unreal.Tests.test_connections import node, graph, simple, folded
from Tools.Unreal.Validation import refactor


def audited(g):
    graphs = g.get("graphs", [g])
    for item in graphs:
        item.update(compile_status="UpToDate", findings=[])
        for n in item["nodes"].values():
            n["defaults"] = {}
    return g


class GroupTests(unittest.TestCase):
    def model(self):
        nodes = {
            "a": node("K2Node_Event"), "b": node("K2Node_CustomEvent"),
            "left": node(), "right": node(), "shared": node(),
            "value": dict(kind="Get", inputs={}, outputs={"v": "float"}),
            "one": node(), "two": node()
        }
        nodes["left"]["inputs"]["x"] = "float"
        nodes["right"]["inputs"]["x"] = "float"
        return graph(nodes, [["a", "out", "left", "in"], ["b", "out", "right", "in"],
                             ["left", "out", "shared", "in"], ["right", "out", "shared", "in"],
                             ["value", "v", "left", "x"], ["value", "v", "right", "x"],
                             ["one", "out", "two", "in"]])

    def test_shared_dependencies_and_orphans(self):
        g = self.model()
        report = refactor.plan(g)
        self.assertEqual(report["shared"], ["shared", "value"])
        self.assertEqual(report["groups"]["a"]["nodes"], ["left"])
        self.assertEqual(len(report["groups"]["a"]["boundary"]), 3)
        self.assertEqual(report["unassigned"][0]["nodes"], ["one", "two"])
        self.assertEqual(report["outside"], ["a", "b", "one", "shared", "two", "value"])
        self.assertTrue(json.dumps(report))

    def test_selected_entry_excludes_other_logic(self):
        result = refactor.plan(self.model(), {"main": ["a"]})
        self.assertEqual(result["groups"]["main"]["nodes"], ["left"])
        self.assertIn("right", result["outside"])
        self.assertIn("value", result["shared"])

    def test_merge_roots_and_handle_cycle(self):
        data = self.model()
        data["wires"].append(["shared", "out", "left", "in"])
        before = deepcopy(data)
        result = refactor.plan(data, {"all": ["a", "b"]})
        self.assertEqual(result["groups"]["all"]["nodes"], ["left", "right", "shared", "value"])
        self.assertEqual(data, before)

    def test_bad_selections(self):
        for groups in [{"x": ["a", "a"]}, {"x": ["a"], "y": ["a"]},
                       {"z": ["left"]}, {"x": []}, {"x": ["absent"]}]:
            with self.assertRaises(ValueError):
                refactor.plan(self.model(), groups)
        with self.assertRaises(ValueError):
            refactor.plan(simple())


class AcceptanceTests(unittest.TestCase):
    def test_collapse_without_changes(self):
        case = dict(before=audited(simple()), after=audited(folded()), graph="Main",
                    expect={"required": [["a", "out", "b", "in"]]})
        result = refactor.verify_batch({"fold": case})
        self.assertTrue(result["passed"], result)
        self.assertFalse(result["requires_review"])
        case["after"]["graphs"][1]["compile_status"] = "Error"
        self.assertFalse(refactor.verify_batch({"fold": case})["passed"])

    def test_expected_branch_swap(self):
        before = audited(graph({"a": node("K2Node_IfThenElse", outputs=("then", "else")),
                                "b": node(), "c": node()},
                               [["a", "then", "b", "in"], ["a", "else", "c", "in"]]))
        after = deepcopy(before)
        after["wires"] = [["a", "then", "c", "in"], ["a", "else", "b", "in"]]
        case = dict(before=before, after=after)
        self.assertFalse(refactor.verify_batch({"branch": case})["passed"])
        case["expect"] = dict(added=after["wires"], removed=before["wires"],
                              required=after["wires"], forbidden=before["wires"])
        self.assertTrue(refactor.verify_batch({"branch": case})["passed"])
        case["expect"]["forbidden"] = after["wires"]
        self.assertFalse(refactor.verify_batch({"branch": case})["passed"])
        case["expect"]["required"] = before["wires"]
        case["expect"]["forbidden"] = []
        self.assertFalse(refactor.verify_batch({"branch": case})["passed"])

    def test_batch_isolation_and_incomplete_proof(self):
        g = audited(simple())
        result = refactor.verify_batch({
            "ok": dict(before=g, after=g),
            "no_audit": dict(before=g, after=simple()),
            "missing": dict(before=g, after={}),
            "bad_option": dict(before=g, after=g, expected={}),
            "grid": dict(before=g, after=dict(g, grid=64)),
            "compile": dict(before=g, after=dict(g, compile_status="Unknown"))
        })
        self.assertFalse(result["passed"])
        self.assertEqual([k for k, v in result["results"].items() if v["passed"]], ["ok"])
        self.assertTrue(json.dumps(result))

    def test_new_backward_exec_is_blocking(self):
        old, new = audited(simple()), audited(simple())
        new["findings"].append(dict(rule="backward_exec", level="error", nodes=["a", "b"]))
        result = refactor.verify_batch({"move": dict(before=old, after=new)})
        self.assertFalse(result["passed"])
        self.assertEqual(result["results"]["move"]["errors"][0]["rule"], "backward_exec")

    def test_findings_and_defaults(self):
        g = audited(simple())
        f = dict(rule="backward_exec", nodes=["a", "b"], level="error")
        g["findings"].append(f)
        after = deepcopy(g)
        case = dict(before=g, after=after)
        def check():
            return refactor.verify_batch({"main": case})
        self.assertTrue(check()["passed"])
        self.assertTrue(check()["requires_review"])
        after["findings"].append(dict(rule="branch_lanes", level="review", nodes=["a"]))
        self.assertFalse(check()["passed"])
        after["findings"].pop()
        after["nodes"]["b"]["defaults"] = {"x": "new"}
        self.assertFalse(check()["passed"])
        case["expect"] = dict(structural_nodes=["b"])
        self.assertTrue(check()["passed"])
        after["findings"].append(f)
        self.assertFalse(check()["passed"])


class AdapterTests(unittest.TestCase):
    @unittest.skipUnless((Path(__file__).resolve().parents[1] / "Blueprint/audit.py").is_file(),
                         "This project has removed the optional editor adapter")
    def test_readback_is_recursive_and_read_only(self):
        # Load the actual adapter with temporary editor bindings, independent of other tests.
        model = folded()
        for g in model["graphs"]:
            for n in g["nodes"].values():
                if n["kind"] == "Call":
                    n["inputs"]["param"] = "float"
        data = {g["graph"]: g for g in model["graphs"]}
        class Service:
            @staticmethod
            def list_graphs(path):
                return [Obj(graph_name=k, node_count=len(g["nodes"]), graph_kind="function")
                        for k, g in data.items()]

            @staticmethod
            def get_nodes_in_graph(path, graph, include_pins):
                values = []
                for i, (k, n) in enumerate(data[graph]["nodes"].items()):
                    pins = [Obj(pin_name=p, is_input=side == "inputs", pin_type=t,
                                default_value="sample-value")
                            for side in ("inputs", "outputs") for p, t in n[side].items()]
                    values.append(Obj(pins=pins, node_type=n["kind"], node_id=k, pos_x=i*400,
                                      pos_y=0, node_title=n.get("title", k)))
                return values

            @staticmethod
            def get_connections(path, graph):
                return [Obj(source_node_id=a, source_pin_name=o, target_node_id=b, target_pin_name=i)
                        for a, o, b, i in data[graph]["wires"]]

            @staticmethod
            def analyze_graph_layout(*args):
                return "{}", ""

            @staticmethod
            def get_graph_summary(*args):
                return Obj(compile_status="UpToDate")

        memory = {}
        mock_runtime = Obj(output=lambda: Path("mock-output"), require_asset=lambda p: None,
                           write=lambda path, data: memory.update({str(path): json.dumps(data)}))
        spec = importlib.util.spec_from_file_location("Tools.Unreal.Blueprint.audit",
                   Path(__file__).resolve().parents[1] / "Blueprint/audit.py")
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"unreal": Obj(BlueprintService=Service),
                                      "Tools.Unreal.Common.runtime": mock_runtime}):
            spec.loader.exec_module(module)
            res = module.audit("Example", ["Main"], include_composites=True)
        text = memory[res["report"]]
        self.assertNotIn("sample-value", text)
        report = json.loads(text)
        self.assertEqual(len(report["graphs"]), 2)
        self.assertEqual(report["graphs"][1]["compile_status"], "UpToDate")
        self.assertEqual(len(report["graphs"][0]["nodes"]["a"]["defaults"]["param"]), 64)
        case = dict(before=report, after=report, graph="Main")
        self.assertTrue(refactor.verify_batch({"roundtrip": case})["passed"])


if __name__ == "__main__":
    unittest.main()

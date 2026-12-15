# template-sync: shared
"""Synthetic audit snapshots. No project-specific paths, nodes or editor needed."""
import json
import unittest

from Tools.Unreal.Validation import connections as c


def node(kind="Call", inputs=("in",), outputs=("out",), **kw):
    return dict(kind=kind, inputs=dict.fromkeys(inputs, "exec"),
                outputs=dict.fromkeys(outputs, "exec"), **kw)


def graph(nodes, wires, name="Main"):
    return dict(asset="Example", graph=name, nodes=nodes, wires=wires)


def simple():
    return graph({"a": node(), "b": node()}, [["a", "out", "b", "in"]])


def folded():
    main = graph({"a": node(), "gate": node(c.BOX, title="Nested"), "b": node()},
                 [["a", "out", "gate", "in"], ["gate", "out", "b", "in"]])
    inner = graph({"first": node(c.PORT, (), ("in",)), "last": node(c.PORT, ("out",), ()),
                   "via": node(c.KNOT)}, [["first", "in", "via", "in"],
                                         ["via", "out", "last", "out"]], "Nested")
    return dict(graphs=[main, inner])


class ConnectionTests(unittest.TestCase):
    def test_count_is_not_identity(self):
        a, b = simple(), simple()
        b["nodes"]["b"]["inputs"]["other"] = "exec"
        b["wires"][0][3] = "other"
        diff = c.compare(a, b)
        self.assertFalse(diff["same_connections"])
        self.assertEqual(diff["logical"], {"added": b["wires"], "removed": a["wires"]})
        self.assertEqual(diff["structural_nodes"], ["b"])

    def test_integer_zero_and_multiplicity(self):
        g = graph({0: node(), 1: node()}, [[0, "out", 1, "in"]])
        back = json.loads(json.dumps(g))
        self.assertTrue(c.compare(g, back)["same_structure"])
        back["wires"] *= 2
        self.assertEqual(c.compare(g, back)["logical"]["added"], [["0", "out", "1", "in"]])

    def test_composite_and_reroute(self):
        changed = c.compare(simple(), folded(), "Main")
        self.assertTrue(changed["same_structure"])
        self.assertEqual(len(changed["raw"]["added"]), 4)
        self.assertEqual(changed["logical"]["added"], [])
        self.assertTrue(json.dumps(changed))

    def test_real_node_relocated_inside_nested_composite(self):
        before = simple()
        before["nodes"]["x"] = node()
        before["wires"] = [["a", "out", "x", "in"], ["x", "out", "b", "in"]]
        new = folded()
        sub = new["graphs"][1]
        sub["nodes"]["via"] = node(c.BOX, subgraph="Deep")
        deep = graph({"i": node(c.PORT, (), ("in",)), "o": node(c.PORT, ("out",), ()),
                      "x": node()}, [["i", "in", "x", "in"], ["x", "out", "o", "out"]], "Deep")
        new["graphs"].append(deep)
        diff = c.compare(before, new, "Main")
        self.assertTrue(diff["same_structure"])
        self.assertIn("graph", diff["changed_nodes"]["x"])
        deep["nodes"]["x"]["kind"] = "OtherCall"
        self.assertFalse(c.compare(before, new, "Main")["same_structure"])

    def test_fanout_and_real_cycle(self):
        old = simple()
        old["nodes"]["c"] = node()
        old["wires"].extend([["a", "out", "c", "in"], ["c", "out", "a", "in"]])
        new = graph(dict(old["nodes"], k=node(c.KNOT)),
                    [["a", "out", "k", "in"], ["k", "out", "b", "in"],
                     ["k", "out", "c", "in"], ["c", "out", "a", "in"]])
        self.assertTrue(c.compare(old, new)["same_structure"])

    def test_visual_and_value_changes(self):
        old, new = simple(), simple()
        new["nodes"]["a"]["x"] = 400
        self.assertTrue(c.compare(old, new)["same_structure"])
        new["nodes"]["a"]["defaults"] = {"in": "updated"}
        self.assertFalse(c.compare(old, new)["same_structure"])

    def test_unresolved_boundaries(self):
        for issue in ("missing", "ambiguous", "duplicate", "unpaired", "mixed"):
            report = folded()
            inner = report["graphs"][1]
            if issue == "missing":
                report["graphs"].pop()
            elif issue == "ambiguous":
                inner["nodes"]["duplicate"] = node(c.PORT, (), ("in",))
            elif issue == "duplicate":
                inner["nodes"]["a"] = node()
            elif issue == "unpaired":
                inner["wires"].pop()
            else:
                inner["asset"] = "Other"
            with self.subTest(issue=issue), self.assertRaises(ValueError):
                c.topology(report, "Main")

    def test_bad_inputs(self):
        for wire in [["a", "out", "absent", "in"], ["a", "in", "b", "in"], ["a", "out"]]:
            g = simple()
            g["wires"] = [wire]
            with self.assertRaises(ValueError):
                c.topology(g)
        other = simple()
        other["asset"] = "Other"
        with self.assertRaises(ValueError):
            c.compare(simple(), other)

    def test_merged_execution_paths_retain_both_sources(self):
        direct = graph({"a": node(outputs=("done", "cancel")), "b": node()},
                       [["a", "done", "b", "in"], ["a", "cancel", "b", "in"]])
        routed = graph(dict(direct["nodes"], k=node(c.KNOT)),
                       [["a", "done", "k", "in"], ["a", "cancel", "k", "in"], ["k", "out", "b", "in"]])
        self.assertTrue(c.compare(direct, routed)["same_structure"])
        routed["wires"].pop(1)
        self.assertEqual(c.compare(direct, routed)["logical"]["removed"], [["a", "cancel", "b", "in"]])
        routed["wires"].append(routed["wires"][0])
        with self.assertRaises(ValueError):
            c.topology(routed)
        routed["wires"][-1] = ["a", "cancel", "k", "in"]
        routed["nodes"]["k"]["inputs"]["in"] = "bool"
        with self.assertRaises(ValueError):
            c.topology(routed)

    def test_bad_reroutes(self):
        g = graph({"x": node(c.KNOT), "y": node(c.KNOT)},
                  [["x", "out", "y", "in"], ["y", "out", "x", "in"]])
        with self.assertRaisesRegex(ValueError, "Cycle"):
            c.topology(g)
        g["wires"].pop()
        with self.assertRaises(ValueError):
            c.topology(g)


if __name__ == "__main__":
    unittest.main()

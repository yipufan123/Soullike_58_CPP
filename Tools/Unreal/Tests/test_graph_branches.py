# template-sync: shared
"""Make sure branch layout checks accept the numeric node ID zero."""
import unittest

from Tools.Unreal.Validation.graph import BRANCH, inspect


class BranchLayoutTests(unittest.TestCase):
    def test_zero_id_is_a_real_target(self):
        def node(x, y, kind="Call"):
            return dict(kind=kind, title=kind, x=x, y=y, w=120, h=64,
                        inputs={"in": "exec"}, outputs={"then": "exec", "else": "exec"})

        graph = dict(kind="Function", nodes={2: node(0, 0, BRANCH), 0: node(240, 240), 1: node(240, 0)},
                     wires=[(2, "then", 0, "in"), (2, "else", 1, "in")])
        self.assertIn("branch_lanes", {f["rule"] for f in inspect(graph)})
        graph["nodes"][0]["y"] = -240
        self.assertNotIn("branch_lanes", {f["rule"] for f in inspect(graph)})

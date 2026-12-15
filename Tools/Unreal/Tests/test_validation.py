import unittest


from Tools.Unreal.Validation.graph import BRANCH, KNOT, SET, inspect


def sample(count=6, kind=SET):
    nodes = {i: dict(x=i * 240, y=0, w=140, h=80, kind=kind, title=str(i),
                     inputs={"in": "exec", "value": "bool"},
                     outputs={"then": "exec", "else": "exec", "ReturnValue": "bool"})
             for i in range(count)}
    return dict(kind="Function", nodes=nodes, wires=[(i, "then", i+1, "in") for i in range(count-1)])


def rules(graph, **options):
    return {f["rule"] for f in inspect(graph, **options)}


class GraphTests(unittest.TestCase):
    def test_consecutive_sets(self):
        self.assertNotIn("set_chain", rules(sample(4)))
        self.assertIn("set_chain", rules(sample(5)))
        self.assertNotIn("set_chain", rules(sample(5), set_helper=True))
        g = sample(5)
        g["kind"] = "Ubergraph"
        self.assertIn("set_chain", rules(g, set_helper=True))
        g["nodes"][2]["kind"] = "Call"
        self.assertNotIn("set_chain", rules(g))

    def test_layout(self):
        g = sample(3)
        g["nodes"][1]["y"] = 24
        self.assertNotIn("set_alignment", rules(g))
        g["nodes"][1]["y"] += 1
        self.assertIn("set_alignment", rules(g))
        g["nodes"][2]["x"] = 0
        self.assertTrue({"same_position", "backward_exec"} <= rules(g))
        g["nodes"][2]["x"] = 150
        self.assertIn("node_spacing", rules(g))

    def test_event_and_comments(self):
        g = sample(30, "Call")
        g["kind"] = "Ubergraph"
        self.assertNotIn("event_size", rules(g))
        g["nodes"][30] = dict(g["nodes"][0], kind="EdGraphNode_Comment", title="[初始化]")
        self.assertFalse({"missing_comment_box", "event_size"} & rules(g))
        g["nodes"][30]["kind"] = "Call"
        self.assertTrue({"missing_comment_box", "event_size"} <= rules(g))

    def test_branches_and_data(self):
        g = sample(6, "Call")
        g["nodes"][2]["kind"] = BRANCH
        g["wires"].append((2, "else", 4, "in"))
        g["wires"].extend((0, "ReturnValue", i, "value") for i in range(2, 6))
        self.assertTrue({"data_fanout", "return_fanout", "branch_lanes", "data_span",
                         "data_cross_branch"} <= rules(g))
        g["nodes"][4]["kind"] = KNOT
        self.assertNotIn("data_fanout", rules(g))

    def test_cycle_and_unresolved_pin(self):
        g = sample(4)
        g["wires"].extend([(3, "then", 0, "in"), (0, "unknown", 2, "value"), (3, "then", 15, "in")])
        self.assertTrue({"backward_exec", "missing_endpoint", "unknown_pin"} <= rules(g))

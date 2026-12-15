# template-sync: shared
"""Editor-free checks of scoping, sparse snapshots and evidence failures."""
from pathlib import Path
import sys
from types import SimpleNamespace as Obj
import unittest
from unittest.mock import Mock, patch

from Tools.Unreal import Common
from Tools.Unreal.Common import preflight as pf, vibeue_skills as skills


A = "/Game/Example/BP_First"
B = "/Game/Example/BP_Second"


class Routes(unittest.TestCase):
    def test_request(self):
        ids = [skills.PREFIX + k for k in ("blueprint_graphs__node_layout", "umg_widgets__reference")]
        req = skills.request("layout", "widget-fields", "layout", available=dict.fromkeys(ids))
        self.assertEqual(req["arguments"], {"skillPaths": ids})
        self.assertEqual(req["tool_name"], "GetSkills")
        self.assertIsNone(skills.request("layout", loaded=ids))
        self.assertEqual(len(skills.request(*skills.ROUTES)["arguments"]["skillPaths"]), 8)
        self.assertEqual(skills.request("widget-fields", "layout", loaded=ids[:1],
                                        available={"returnValue": ids})["arguments"]["skillPaths"], ids[1:])
        with self.assertRaises(LookupError):
            skills.request("layout", available=[])
        with self.assertRaises(ValueError):
            skills.request("unknown")


class Preflight(unittest.TestCase):
    def setUp(self):
        self.rt = Mock(__file__=__file__)
        self.rt.root.return_value = Path(__file__).resolve().parents[3]
        self.rt.world.side_effect = lambda pie=False: None if pie else "world"
        self.rt.package.return_value = "world"
        self.ue = Mock()
        self.api = self.ue.BlueprintService
        self.ue.get_editor_subsystem.return_value.is_in_play_in_editor.return_value = False
        self.enterContext(patch.dict(sys.modules, unreal=self.ue))
        self.enterContext(patch.object(Common, "runtime", self.rt, create=True))

    def test_guard(self):
        self.assertIs(pf.editor(A, A), self.ue)
        self.rt.require_asset.assert_called_once_with(A)
        with self.assertRaises(ValueError):
            pf.editor(expected_world="another")
        self.ue.get_editor_subsystem.return_value.is_in_play_in_editor.return_value = True
        with self.assertRaises(ValueError):
            pf.focus()
        self.api.get_focused_graph_context.assert_not_called()
        self.ue.get_editor_subsystem.return_value.is_in_play_in_editor.return_value = False
        self.rt.root.return_value = self.rt.root.return_value.parent
        with self.assertRaises(ValueError):
            pf.editor()

    def test_widget_scope(self):
        api = self.ue.WidgetService
        api.validate.return_value = Obj(is_valid=True, errors=[])
        btn = Obj(widget_name="Accept", widget_class="Button", parent_widget="Main",
                  slot_info=Obj(slot_type="Box"),
                  properties=[Obj(property_name="ClickMethod", current_value="DownAndUp"),
                              Obj(property_name="NotRequested", current_value="Large")])
        api.get_component_snapshot.return_value = btn
        wants = {"Accept": {"ClickMethod": "DownAndUp", "slot_type": "Box", "parent_widget": "Main"}}
        report = pf.widget(A, wants)
        self.assertTrue(report["passed"])
        self.assertNotIn("NotRequested", report["controls"]["Accept"])
        api.get_widget_snapshot.assert_not_called()
        api.get_widget_snapshot.return_value = [btn]
        self.assertEqual(pf.widget(A, wants, full=True)["tree_count"], 1)
        api.get_component_snapshot.assert_called_once()
        self.assertFalse(pf.widget(A, {"Missing": {}})["passed"])
        self.assertFalse(pf.widget(A, {"Accept": {"Missing": None}})["passed"])
        self.assertFalse(pf.widget(A, {"Accept": {"ClickMethod": "MouseDown"}})["passed"])
        api.get_widget_snapshot.return_value = [btn, btn]
        with self.assertRaises(ValueError):
            pf.widget(A, full=True)
        api.validate.return_value = Obj(is_valid=False, errors=["Orphaned"])
        self.assertFalse(pf.widget(A, full=True)["passed"])

    def test_component_scope_and_untruncated_values(self):
        def component(parent):
            return Obj(component_name="Mesh", component_class="MeshComponent",
                       attach_parent=parent, is_scene_component=True, is_root_component=False)
        self.api.get_component_hierarchy.side_effect = lambda path: [component("One" if path == A else "Two")]
        self.api.get_component_property.side_effect = lambda path, name, key: "x" * 70 + path
        self.api.compare_components.return_value = "Property 'Other' only in A (bool)"
        r = pf.components(A, "Mesh", B, "Mesh", fields=["Label"], overview=True)
        self.assertEqual(set(r["differences"]), {"attach_parent", "Label"})
        self.assertEqual(r["other_hints"]["items"], ["Other"])
        self.assertFalse(r["passed"])
        self.api.get_component_hierarchy.reset_mock()
        self.assertTrue(pf.components(A, "Mesh", A, "Mesh", overview=True)["passed"])
        self.api.get_component_hierarchy.assert_called_once_with(A)
        with self.assertRaises(ValueError):
            pf.components(A, "Missing", B, "Mesh")
        self.api.get_component_property.side_effect = None
        self.api.get_component_property.return_value = None
        with self.assertRaises(ValueError):
            pf.components(A, "Mesh", B, "Mesh", fields=["Missing"])

    def test_input_full_path_and_rule_levels(self):
        api = self.ue.InputService
        api.get_input_action_info.return_value = Obj(action_path=A, value_type="Boolean")
        api.get_mapping_context_info.return_value = Obj(context_path=B, mapped_actions=[])
        self.ue.load_asset.return_value.get_editor_property.side_effect = lambda k: (
            [Obj(get_class=lambda: Obj(get_name=lambda: "Hold"))] if k == "triggers" else [])
        m = Obj(action_path=A + ".BP_First", mapping_index=7, key_name="Right",
                trigger_count=1, modifier_count=1)
        api.get_mappings.return_value = [Obj(action_path="/Game/Example/Other/BP_First.BP_First"), m]
        api.get_triggers.return_value = [Obj(trigger_index=0, type_name="Tap")]
        api.get_modifiers.return_value = [Obj(modifier_index=0, type_name="Scale")]
        r = pf.input_action(A, B, value_type="Boolean", keys=["Right"],
                            action_rules={"triggers": ["Hold"]},
                            key_rules={"Right": {"triggers": ["Tap"], "modifiers": ["Scale"]}})
        self.assertTrue(r["passed"])
        api.get_triggers.assert_called_once_with(B, 7)
        self.assertFalse(pf.input_action(A, B, value_type="Axis1D")["passed"])
        self.assertFalse(pf.input_action(A, B, keys=["Left"])["passed"])
        self.assertFalse(pf.input_action(A, B, key_rules={"Right": {"triggers": []}})["passed"])
        self.assertFalse(pf.input_action(A, B, action_rules={"triggers": []})["passed"])
        api.get_modifiers.return_value = []
        with self.assertRaises(ValueError):
            pf.input_action(A, B)
        api.get_mappings.return_value = [Obj(action_path="/Game/Example/Other/BP_First.BP_First")]
        self.assertFalse(pf.input_action(A, B)["passed"])
        api.get_mapping_context_info.return_value = None
        with self.assertRaises(ValueError):
            pf.input_action(A, B)

    def test_selection_and_pagination(self):
        ctx = Obj(found=False, asset_path=A + ".BP_First", graph_name="Main",
                  editor_type="MaterialEditor", graph_kind="Function", selected_nodes=[])
        self.api.get_focused_graph_context.return_value = ctx
        self.assertEqual(pf.focus()["status"], "no_focus")
        ctx.found = True
        self.assertEqual(pf.focus()["status"], "not_blueprint")
        ctx.editor_type = "BlueprintEditor"
        self.assertEqual(pf.focus(asset=B)["status"], "scope_mismatch")
        self.assertEqual(pf.focus(graph="Other")["status"], "scope_mismatch")
        self.api.get_selected_nodes.assert_not_called()
        self.api.get_selected_nodes.return_value = []
        self.assertEqual(pf.focus()["status"], "no_selection")
        ctx.selected_nodes = [Obj(node_id=g, node_title="Title", node_type="Type") for g in ("b", "a")]
        self.assertEqual(pf.focus()["status"], "selection_changed")
        self.api.get_selected_nodes.return_value = list(reversed(ctx.selected_nodes))
        r = pf.focus(asset=A, graph="Main", limit=1)
        self.assertEqual(r["selection"]["next"], 1)
        self.assertEqual(r["selection"]["items"][0]["id"], "a")
        self.assertEqual(pf.focus(offset=1)["selection"]["items"][0]["id"], "b")
        self.api.get_selected_nodes.assert_called_with(A)
        self.api.get_nodes_in_graph.assert_not_called()

    def test_graph_required_before_query(self):
        self.api.list_graphs.return_value = [Obj(graph_name="Main")]
        with self.assertRaises(ValueError):
            pf.call(A, "Missing", "Function")
        self.api.function_call_exists.assert_not_called()
        self.api.function_call_exists.return_value = False
        self.assertFalse(pf.call(A, "Main", "Function")["direct_name_match"])
        self.api.function_call_exists.return_value = True
        self.assertTrue(pf.call(A, "Main", "Function")["direct_name_match"])
        self.api.get_nodes_in_graph.assert_not_called()


if __name__ == "__main__":
    unittest.main()

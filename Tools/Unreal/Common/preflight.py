# template-sync: shared
"""Read-only VibeUE preflight. Return only requested evidence, never edit or start play."""
from pathlib import Path
import re

from . import session
from ..Validation.connections import need


def editor(*assets, expected_world=None):
    """Reject stale imports, play sessions and incomplete package paths before any service read."""
    import unreal
    from . import runtime
    root = Path(__file__).resolve().parents[3]
    need(runtime.root() == root and Path(runtime.__file__).resolve().is_relative_to(root),
         "Editor project and tool paths differ")
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    need(level and not level.is_in_play_in_editor() and not runtime.world(True), "Wait for PIE to finish")
    current = runtime.package(runtime.world())
    need(current and (expected_world is None or current == expected_world), f"Check editor map: {current}")
    for asset in dict.fromkeys(assets):
        runtime.require_asset(asset)
    return unreal


def _package(path):
    """Only accept a package or its canonical top-level object."""
    package, dot, obj = path.partition(".")
    need(package.startswith("/") and (not dot or obj == package.rsplit("/", 1)[-1]),
         f"Unexpected object path: {path}")
    return package


def _differences(expected, actual):
    return {k: dict(expected=v, actual=actual.get(k)) for k, v in expected.items()
            if k not in actual or actual[k] != v}


def widget(asset, controls=None, *, full=False):
    """Validate the tree and check class, parent, slot type or exact exported property values."""
    controls = {} if controls is None else controls
    need(isinstance(controls, dict) and (controls or full), "Provide named controls or request full=True")
    api = editor(asset).WidgetService
    result = api.validate(asset)
    issues = [str(e) for e in result.errors]
    if not result.is_valid and not issues:
        issues.append(str(result.validation_message) or "Invalid widget tree")
    tree = {}
    if full and result.is_valid:
        for item in api.get_widget_snapshot(asset):
            need(item.widget_name and item.widget_name not in tree, "Missing or duplicate widget name")
            tree[item.widget_name] = item
        need(tree, "Empty widget snapshot")
    checked = {}
    for name, expected in controls.items():
        need(isinstance(name, str) and name.strip() and isinstance(expected, dict),
             "Provide a widget name and a dictionary of expected fields")
        if not result.is_valid:
            break
        item = tree.get(name) if full else api.get_component_snapshot(asset, name)
        if not item or item.widget_name != name:
            issues.append(f"Missing widget: {name}")
            continue
        values = dict(widget_class=item.widget_class, parent_widget=item.parent_widget,
                      slot_type=item.slot_info.slot_type)
        for prop in item.properties:
            if prop.property_name in expected:
                need(prop.property_name not in values, f"Ambiguous field: {prop.property_name}")
                values[prop.property_name] = prop.current_value
        delta = _differences(expected, values)
        if delta:
            issues.append({name: delta})
        checked[name] = values
    return dict(asset=asset, passed=not issues, issues=issues, controls=checked,
                tree_count=len(tree) if tree else None)


def _component(api, asset, name, fields, hierarchy):
    matches = [c for c in hierarchy if c.component_name == name]
    need(len(matches) == 1, f"Missing or ambiguous component: {asset} / {name}")
    c = matches[0]
    need(c.component_class, f"Missing component class: {name}")
    need(not c.is_scene_component or c.is_root_component or c.attach_parent,
         f"Attachment not reported: {name}")
    values = dict(component_class=c.component_class, attach_parent=c.attach_parent,
                  is_root_component=c.is_root_component)
    for key in fields:
        need(isinstance(key, str) and key.strip() and key not in values, f"Invalid property: {key}")
        value = api.get_component_property(asset, name, key)
        need(isinstance(value, str), f"Property unavailable: {name}.{key}")
        values[key] = value
    return values


def components(left_asset, left, right_asset, right, *, fields=(), overview=False):
    """Compare two templates by class, attachment and explicit fields. Extra plugin hints never gate."""
    need(isinstance(fields, (tuple, list)), "Pass a list of property names")
    api = editor(left_asset, right_asset).BlueprintService
    trees = {path: api.get_component_hierarchy(path) for path in dict.fromkeys((left_asset, right_asset))}
    a = _component(api, left_asset, left, fields, trees[left_asset])
    b = _component(api, right_asset, right, fields, trees[right_asset])
    changes = _differences(a, b)
    report = dict(reference=[left_asset, left], target=[right_asset, right],
                  checked=list(a), passed=not changes, differences=changes)
    if overview:
        # Native difference text truncates long values. Use names only, not parsed values.
        raw = api.compare_components(left_asset, left, right_asset, right)
        need(isinstance(raw, str) and raw, "Component comparison unavailable")
        names = list(dict.fromkeys(re.findall(r"^Property '([^']+)' ", raw, flags=re.M)))
        need(names or raw == "Components are identical", "Unrecognized component diff")
        report["other_hints"] = session.page("component_hints", [n for n in names if n not in a])
    return report


def _action_rules(obj, field):
    return [item.get_class().get_name() for item in obj.get_editor_property(field)]


def _mapping_rules(api, context, mapping, field):
    read = api.get_triggers if field == "trigger" else api.get_modifiers
    rows = read(context, mapping.mapping_index)
    need(len(rows) == getattr(mapping, field + "_count"), f"Incomplete {field} list")
    names = []
    for i, row in enumerate(rows):
        need(getattr(row, field + "_index") == i and row.type_name, f"Invalid {field} entry")
        names.append(row.type_name)
    return names


def input_action(action, context, *, value_type=None, keys=(), action_rules=None, key_rules=None):
    """Check the exact IA in one IMC. Rules specify ordered trigger/modifier class names."""
    need(isinstance(keys, (list, tuple)) and all(isinstance(k, str) and k for k in keys),
         "Pass a list of required keys")
    key_rules = {} if key_rules is None else key_rules
    action_rules = {} if action_rules is None else action_rules
    need(isinstance(key_rules, dict) and all(isinstance(k, str) and k for k in key_rules),
         "Provide expected rules by key")
    for spec in (action_rules, *key_rules.values()):
        need(isinstance(spec, dict) and set(spec) <= {"triggers", "modifiers"}
             and all(isinstance(v, list) and all(isinstance(s, str) and s for s in v)
                     for v in spec.values()), "Expected lists of trigger or modifier class names")
    ue = editor(action, context)
    api = ue.InputService
    info = api.get_input_action_info(action)
    imc = api.get_mapping_context_info(context)
    need(info and _package(info.action_path) == action and info.value_type and info.value_type != "Unknown",
         f"Unreadable action: {action}")
    need(imc and _package(imc.context_path) == context, f"Unreadable context: {context}")
    obj = ue.load_asset(action)
    need(obj, f"Missing action: {action}")
    rules = {name: _action_rules(obj, name) for name in ("triggers", "modifiers")}
    issues = []
    if value_type is not None and value_type != info.value_type:
        issues.append(dict(value_type=dict(expected=value_type, actual=info.value_type)))
    delta = _differences(action_rules, rules)
    if delta:
        issues.append(dict(action_rules=delta))
    mappings = []
    indices = set()
    for m in api.get_mappings(context):
        if not m.action_path or _package(m.action_path) != action:
            continue
        need(m.mapping_index >= 0 and m.mapping_index not in indices and m.key_name not in ("", "None"),
             "Invalid mapping index or key")
        indices.add(m.mapping_index)
        row = dict(index=m.mapping_index, key=m.key_name,
                   triggers=_mapping_rules(api, context, m, "trigger"),
                   modifiers=_mapping_rules(api, context, m, "modifier"))
        mappings.append(row)
        delta = _differences(key_rules.get(m.key_name, {}), row)
        if delta:
            issues.append(dict(index=m.mapping_index, key=m.key_name, differences=delta))
    if not mappings:
        issues.append("Action not mapped in this context")
    missing = (set(keys) | set(key_rules)).difference(m["key"] for m in mappings)
    if missing:
        issues.append(dict(missing_keys=sorted(missing)))
    return dict(action=action, context=context, value_type=info.value_type, action_rules=rules,
                mappings=mappings, passed=not issues, issues=issues)


def focus(*, asset=None, graph=None, offset=0, limit=5, meter=None):
    """Only return selection for a matching focused Blueprint editor. No opening or changing tabs."""
    api = editor().BlueprintService
    ctx = api.get_focused_graph_context()
    if not ctx.found:
        return dict(status="no_focus")
    if ctx.editor_type not in ("BlueprintEditor", "WidgetBlueprintEditor", "AnimationBlueprintEditor"):
        return dict(status="not_blueprint", editor_type=ctx.editor_type)
    path = _package(ctx.asset_path)
    need(ctx.graph_name, "Missing focused graph name")
    scope = dict(asset=path, graph=ctx.graph_name, kind=ctx.graph_kind)
    if (asset is not None and path != asset) or (graph is not None and graph != ctx.graph_name):
        return dict(status="scope_mismatch", **scope)
    editor(path)
    nodes = api.get_selected_nodes(path)
    ids = [n.node_id for n in nodes]
    if (not all(ids) or len(set(ids)) != len(ids)
            or sorted(ids) != sorted(n.node_id for n in ctx.selected_nodes)):
        return dict(status="selection_changed", **scope)
    rows = sorted((dict(id=n.node_id, title=n.node_title.split("\n")[0], kind=n.node_type)
                   for n in nodes), key=lambda row: row["id"])
    return dict(status="selected" if rows else "no_selection", **scope,
                selection=session.page("selection", rows, offset=offset, limit=limit, meter=meter))


def call(asset, graph, function):
    """Name-only direct-call hint. A miss says nothing about interface or dynamic dispatch."""
    need(all(isinstance(n, str) and n.strip() for n in (graph, function)), "Specify graph and function")
    api = editor(asset).BlueprintService
    need(sum(g.graph_name == graph for g in api.list_graphs(asset)) == 1,
         f"Missing or ambiguous graph: {graph}")
    found = api.function_call_exists(asset, graph, function)
    need(type(found) is bool, "Call lookup unavailable")
    return dict(asset=asset, graph=graph, function=function, direct_name_match=found)

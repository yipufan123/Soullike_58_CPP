# template-sync: shared
"""Build narrow AgentSkillToolset requests. Skill bodies stay in the plugin."""
import argparse
import json


ROUTES = {
    "layout": "blueprint_graphs__node_layout",
    "graph": "blueprint_graphs",
    "components": "blueprints__introspection",
    "blueprint": "blueprints",
    "widget-fields": "umg_widgets__reference",
    "widget": "umg_widgets",
    "input": "enhanced_input",
    "pie": "pie_testing",
}
PREFIX = "/VibeUE/Python/init_unreal_PY.VibeUE_"


def request(*tasks, available=None, loaded=()):
    """Use this session's ListSkills paths and previously loaded paths when known."""
    if not tasks or any(t not in ROUTES for t in tasks):
        raise ValueError("Choose one or more tasks from " + ", ".join(ROUTES))
    if isinstance(available, str) or isinstance(loaded, str):
        raise TypeError("Pass collections of complete skill paths")
    paths = list(dict.fromkeys(PREFIX + ROUTES[t] for t in tasks))
    if available is not None:
        if isinstance(available, dict) and "returnValue" in available:
            available = available["returnValue"]
        missing = set(paths).difference(available)
        if missing:
            raise LookupError("Check ListSkills for " + ", ".join(sorted(missing)))
    seen = set(loaded)
    remaining = [p for p in paths if p not in seen]
    if not remaining:
        return None
    return dict(toolset_name="ToolsetRegistry.AgentSkillToolset", tool_name="GetSkills",
                arguments=dict(skillPaths=remaining))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tasks", nargs="+", choices=ROUTES)
    parser.add_argument("--loaded", action="append", default=[], help="Already loaded full skill path")
    args = parser.parse_args()
    print(json.dumps(request(*args.tasks, loaded=args.loaded), separators=(",", ":")))

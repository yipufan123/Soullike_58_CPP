"""Editor adapters. Keep project-specific maps and asset names in the calling suite."""
import json
import re
from pathlib import Path

import unreal


def root():
    return Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()


def output():
    folder = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())) / "BlueprintAutomation"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def write(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    temp.replace(path)
    return str(path)


def checked(raw):
    response = json.loads(raw)
    if not response.get("success", False):
        raise RuntimeError(response)
    return response


def world(pie=False):
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    return editor.get_game_world() if pie else editor.get_editor_world()


def package(obj):
    # Only strip PIE's generated prefix from the package basename.
    return re.sub(r"/UEDPIE_\d+_", "/", obj.get_path_name().split(".", 1)[0]) if obj else ""


def require_asset(path):
    if world(True):
        raise RuntimeError("Editor asset lookups require PIE to finish first")
    if not path.startswith("/") or "." in path or not unreal.EditorAssetLibrary.does_asset_exist(path):
        raise ValueError(f"Expected an existing full package path: {path}")


def bp_class(path):
    require_asset(path)
    cls = unreal.load_class(None, f"{path}.{path.rsplit('/', 1)[1]}_C")
    if not cls:
        raise RuntimeError(f"Missing generated class: {path}")
    return cls


def prop(obj, name):
    return obj.get_editor_property(name)


def strings(obj, name):
    return list(map(str, prop(obj, name)))

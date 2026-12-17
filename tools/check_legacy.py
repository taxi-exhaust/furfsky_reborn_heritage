"""Check Catharsis legacy switches and their active resource dependencies."""

import argparse
import json
import re
import struct
from functools import lru_cache
from pathlib import Path
from zipfile import ZipFile


PACK = Path(__file__).resolve().parents[1] / "catharsis"
LEGACY_PREFIXES = ("legacy_", "theme_legacy_")


def fail(message):
    raise SystemExit(message)


def read(path):
    try:
        return json.loads(path.read_bytes())
    except ValueError as exc:
        fail(f"{path}: {exc}")


def default(option):
    if option["type"] == "boolean":
        return option.get("default", False)
    if option["type"] == "select":
        return [v["value"] for v in option["options"] if v.get("selected")]
    value, = [v["value"] for v in option["options"] if v.get("default")]
    return value


def active(condition, settings):
    kind = condition["condition"]
    if kind == "fabric:not":
        return not active(condition["value"], settings)
    if kind in ("fabric:or", "fabric:and"):
        combine = any if kind == "fabric:or" else all
        return combine(active(c, settings) for c in condition["values"])
    if kind != "catharsis:config" or condition["pack"] != "fursky":
        fail(f"Unknown condition {condition}")
    setting = settings[condition["id"]]
    value = condition.get("value", True)
    return value in setting if isinstance(setting, list) else setting == value


def key(name, folder="", suffix=""):
    namespace, sep, path = name.partition(":")
    if not sep:
        namespace, path = "minecraft", name
    return f"{namespace}/{folder}{path}{suffix}"


def links(obj):
    if isinstance(obj, list):
        for value in obj:
            yield from links(value)
    elif isinstance(obj, dict):
        for field, value in obj.items():
            if field in ("model", "parent") and isinstance(value, str):
                if obj.get("type") == "catharsis:model":
                    yield key(value)
                else:
                    yield key(value, "models/", ".json")
            elif field == "textures" and isinstance(value, dict):
                for texture in value.values():
                    if isinstance(texture, dict):
                        texture = texture["sprite"]
                    if not texture.startswith("#"):
                        yield key(texture, "textures/", ".png")
            elif field == "layers" and isinstance(value, list):
                for layer in value:
                    if isinstance(layer, str):
                        yield key(layer)
            elif field == "virtual_state":
                yield key(value, "catharsis/virtual_block_states/", ".json")
            elif field == "layout" and isinstance(value, list):
                for slot in value:
                    yield key(slot["id"], "items/", ".json")
            yield from links(value)


@lru_cache(None)
def references(path):
    return set(links(read(path))) if path.suffix == ".json" else set()


def check_texture(path):
    with path.open("rb") as stream:
        header = stream.read(24)
    if not header.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"):
        fail(f"Invalid PNG header in {path}")
    width, height = struct.unpack(">II", header[16:24])
    metadata = path.with_suffix(".png.mcmeta")
    if not metadata.exists():
        return
    animation = read(metadata).get("animation")
    if animation is None:
        return
    side = min(width, height)
    w = animation.get("width", width if "height" in animation else side)
    h = animation.get("height", height if "width" in animation else side)
    if min(w, h, animation.get("frametime", 1)) <= 0 or width % w or height % h:
        fail(f"Invalid animation dimensions or duration in {metadata}")
    for frame in animation.get("frames", []):
        index = frame if isinstance(frame, int) else frame["index"]
        if not 0 <= index < (width // w) * (height // h):
            fail(f"Animation frame {index} outside {path}")


def resources(directory):
    root = PACK / directory / "assets"
    files = {p.relative_to(root).as_posix(): p for p in root.rglob("*") if p.is_file()}
    if not files:
        fail(f"Empty or missing overlay {directory}")
    if directory.startswith(LEGACY_PREFIXES) or directory == "item_item_shared":
        for name, path in files.items():
            if not re.fullmatch(r"[a-z0-9._-]+/[a-z0-9._/-]+", name):
                fail(f"Invalid resource name {path}")
            if path.suffix == ".png":
                check_texture(path)
            elif path.suffix == ".mcmeta" and not path.with_suffix("").is_file():
                fail(f"Missing texture for {path}")
            elif path.suffix == ".json":
                references(path)
    return files


def check_links(label, files, roots, vanilla):
    seen = set()
    todo = list(roots)
    while todo:
        resource = todo.pop()
        if resource in seen:
            continue
        seen.add(resource)
        path = files[resource]
        for ref in references(path):
            if ref in files:
                todo.append(ref)
            elif ref.startswith("minecraft/models/builtin/"):
                continue
            # Without a client jar, only references supplied by the pack can be checked.
            elif ref.startswith("minecraft/") and all(ref in jar for jar in vanilla):
                continue
            else:
                fail(f"{label}: {path.relative_to(PACK)} requires {ref}")


def verify(vanilla):
    tabs = read(PACK / "config.catharsis.json")
    options = {}
    legacy = {}
    for tab in tabs:
        for option in tab["options"]:
            name = option.get("id")
            if not name:
                continue
            if name in options:
                fail(f"Duplicate option {name}")
            options[name] = option
            if tab["title"]["text"] == "Legacy":
                if not name.startswith("legacy_") or default(option) not in (False, "off"):
                    fail(f"Expected a disabled legacy option, found {name}")
                legacy[name] = option

    entries = read(PACK / "pack.mcmeta")["fabric:overlays"]["entries"]
    layers = {name: resources(name) for name in {e["directory"] for e in entries}}
    base = resources("")
    dirs = {p.name for p in PACK.iterdir() if p.is_dir() and p.name.startswith(LEGACY_PREFIXES)}
    for directory in dirs:
        overlap = layers["theme_legacy"].keys() & layers.get(directory, {}).keys()
        if overlap:
            fail(f"{directory} overrides the existing legacy theme: {sorted(overlap)}")
    defaults = {k: default(o) for k, o in options.items()}
    reached = set()

    def check(label, changes):
        settings = {**defaults, **changes}
        files = base.copy()
        roots = set()
        enabled = set()
        for entry in entries:
            if not active(entry["condition"], settings):
                continue
            directory = entry["directory"]
            layer = layers[directory]
            files.update(layer)
            if directory in dirs:
                enabled.add(directory)
                roots.update(layer)
            else:
                roots.difference_update(layer)
        containers = settings["theme"] == "legacy" and settings["gui_vanilla_gui"]
        if ("theme_legacy_containers" in enabled) != containers:
            fail(f"{label}: container screens must follow the GUI and Color settings")
        # Menu icons and ordinary items use the same sprites with independent switches.
        icons = settings["gui_skyblock_gui"] and settings["legacy_skyblockgui"]
        shared = layers["item_item_shared"].keys() & files.keys()
        if bool(shared) != (icons or settings["item_item"]):
            fail(f"{label}: shared item textures are active in the wrong configuration")
        check_links(label, files, roots, vanilla)
        reached.update(enabled)
        return enabled

    if check("defaults", {}):
        fail("A legacy overlay is active with default settings")
    all_on = {}
    for name, option in legacy.items():
        values = [True] if option["type"] == "boolean" else [
            v["value"] for v in option["options"] if v["value"] != "off"
        ]
        for value in values:
            if not check(name, {name: value}):
                fail(f"No active overlay for {name} = {value}")
        all_on[name] = values[0]
    check("all enabled", all_on)
    check("legacy theme only", {"theme": "legacy"})
    check("vanilla GUI off", {"theme": "legacy", "gui_vanilla_gui": False})
    check("menu icons only", {"legacy_skyblockgui": True, "item_item": False})
    check("both sources off", {"legacy_skyblockgui": True, "gui_skyblock_gui": False, "item_item": False})
    for name, option in options.items():
        if option["type"] == "boolean":
            values = [False]
        elif option["type"] == "select":
            values = [[], [v["value"] for v in option["options"]]]
        else:
            values = [v["value"] for v in option["options"]]
        for value in values:
            check(f"{name} = {value}", {**all_on, name: value})
    if not legacy or reached != dirs:
        fail(f"Unreachable legacy overlays {sorted(dirs - reached)}")
    print(f"Checked {len(legacy)} legacy settings and {len(reached)} overlay directories.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client_jars", type=Path, nargs="*", help="Optional Minecraft client jars")
    vanilla = []
    for jar_path in parser.parse_args().client_jars:
        with ZipFile(jar_path) as jar:
            vanilla.append({p[7:] for p in jar.namelist() if p.startswith("assets/minecraft/")})
    verify(vanilla)

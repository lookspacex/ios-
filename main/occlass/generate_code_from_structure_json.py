import argparse
import json
import os
import re
from typing import Any, Dict, List

from generate_view_class import OCViewGenerator
from generate_view_controller_class import OCViewControllerGenerator
from ocmodel import OCModelGenerator


def collect_model_nodes(nodes: List[Dict[str, Any]], bucket: List[Dict[str, Any]]) -> None:
    for node in nodes:
        if not isinstance(node, dict):
            continue
        bucket.append(node)
        children = node.get("children", [])
        if isinstance(children, list):
            collect_model_nodes(children, bucket)


def ensure_root(payload: Dict[str, Any]) -> Dict[str, Any]:
    vc = payload.get("VC")
    if not isinstance(vc, dict):
        raise ValueError("Invalid structure JSON: missing object key 'VC'")
    classname = vc.get("classname")
    if not isinstance(classname, str) or not classname.strip():
        raise ValueError("Invalid structure JSON: VC.classname is required")
    fields = vc.get("fields", [])
    if not isinstance(fields, list):
        raise ValueError("Invalid structure JSON: VC.fields must be an array")
    return vc


def to_field_name_from_view_class(class_name: str) -> str:
    raw = class_name[:-4] if class_name.endswith("View") else class_name
    token = re.sub(r"[^a-zA-Z0-9]+", " ", raw).strip()
    if not token:
        return "childView"
    parts = token.split()
    return parts[0].lower() + "".join(p.capitalize() for p in parts[1:])


def merge_view_fields_with_children(node: Dict[str, Any]) -> List[Dict[str, Any]]:
    fields = node.get("fields", [])
    merged: List[Dict[str, Any]] = [x for x in fields if isinstance(x, dict)] if isinstance(fields, list) else []

    used_names = {str(x.get("name", "")) for x in merged}
    children = node.get("children", [])
    if not isinstance(children, list):
        return merged

    for child in children:
        if not isinstance(child, dict):
            continue
        cls_name = str(child.get("classname", "")).strip()
        if not cls_name:
            continue
        name = to_field_name_from_view_class(cls_name)
        if name in used_names:
            name = f"{name}Ref"
        used_names.add(name)
        merged.append(
            {
                "name": name,
                "type": "view_ref",
                "class": cls_name,
                "scope": str(child.get("scope", "property")),
                "expose": bool(child.get("expose", False)),
            }
        )
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate VC/View/Model Objective-C files from structure JSON")
    parser.add_argument("--json", required=True, help="Structure JSON path")
    parser.add_argument("--out-root", default="main/occlass/generated", help="Output root directory")
    parser.add_argument("--vc-dir", default="VC", help="VC directory (under out-root)")
    parser.add_argument("--view-dir", default="View", help="View directory (under out-root)")
    parser.add_argument("--model-dir", default="Model", help="Model directory (under out-root)")
    parser.add_argument("--manifest", default="", help="Model registry path")
    parser.add_argument(
        "--type-registry",
        default="",
        help="Type registry JSON path for VC/View generation. Default: main/occlass/config/type_registry.json",
    )
    parser.add_argument("--seed", type=int, default=None, help="Random seed for variant selection")
    args = parser.parse_args()

    with open(args.json, "r", encoding="utf-8") as f:
        payload = json.load(f)
    vc = ensure_root(payload)

    out_root = args.out_root
    vc_out = os.path.join(out_root, args.vc_dir)
    view_out = os.path.join(out_root, args.view_dir)
    model_out = os.path.join(out_root, args.model_dir)
    manifest_path = args.manifest or os.path.join(model_out, "model_registry.json")
    default_registry = os.path.join(os.path.dirname(__file__), "config", "type_registry.json")
    registry_path = args.type_registry or default_registry

    vc_name = vc["classname"].strip()
    vc_fields = vc.get("fields", [])
    view_nodes = vc.get("view", [])
    model_roots = vc.get("model", [])
    if not isinstance(view_nodes, list) or not isinstance(model_roots, list):
        raise ValueError("Invalid structure JSON: VC.view and VC.model must be arrays")

    view_generator = OCViewGenerator(out_dir=view_out, registry_path=registry_path, seed=args.seed)
    model_generator = OCModelGenerator(out_dir=model_out, manifest_path=manifest_path)
    vc_generator = OCViewControllerGenerator(out_dir=vc_out, registry_path=registry_path, seed=args.seed)

    view_class_names: List[str] = []
    for node in view_nodes:
        if not isinstance(node, dict):
            continue
        class_name = str(node.get("classname", "")).strip()
        if not class_name:
            continue
        fields = merge_view_fields_with_children(node)
        view_generator.save_files(class_name=class_name, fields=fields)
        view_class_names.append(class_name)

    model_nodes: List[Dict[str, Any]] = []
    collect_model_nodes(model_roots, model_nodes)
    model_entries = []
    model_class_names: List[str] = []
    for node in model_nodes:
        class_name = str(node.get("classname", "")).strip()
        fields = node.get("fields", [])
        if not class_name or not isinstance(fields, list):
            continue
        model_entries.append(
            model_generator.generate_model_from_field_defs(class_name=class_name, field_defs=fields)
        )
        model_class_names.append(class_name)

    if model_entries:
        model_generator.update_manifest(model_entries)

    vc_generator.save_files(
        class_name=vc_name,
        view_classes=view_class_names,
        model_classes=model_class_names,
        fields=vc_fields,
    )

    print("[ok] all code generated from JSON structure")
    print(f"[ok] output root: {out_root}")


if __name__ == "__main__":
    main()

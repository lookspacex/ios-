import argparse
import json
import os
import random
import re
import sys
from typing import Dict, List


BASIC_TYPES = [
    "string",
    "int",
    "float",
    "double",
    "bool",
    "array",
    "dict",
    "number",
    "data",
    "date",
    "url",
]

UIKIT_TYPES = [
    "UILabel",
    "UIButton",
    "UIImageView",
    "UITextField",
    "UITextView",
    "UIView",
]

DEFAULT_WORDS = [
    "alpha",
    "beta",
    "gamma",
    "delta",
    "omega",
    "title",
    "count",
    "status",
    "detail",
    "value",
    "item",
    "user",
    "order",
]


def load_words(path: str) -> List[str]:
    if not os.path.exists(path):
        return DEFAULT_WORDS[:]
    with open(path, "r", encoding="utf-8") as f:
        words = [line.strip() for line in f if line.strip()]
    return words or DEFAULT_WORDS[:]


def normalize_token(raw: str) -> str:
    token = re.sub(r"[^a-zA-Z0-9]+", " ", raw).strip()
    return token or "Auto"


def pascal_name(raw: str) -> str:
    token = normalize_token(raw)
    return "".join(p.capitalize() for p in token.split())


def camel_name(raw: str) -> str:
    token = normalize_token(raw)
    parts = token.split()
    if not parts:
        return "field"
    return parts[0].lower() + "".join(p.capitalize() for p in parts[1:])


def unique_classname(words: List[str], suffix: str, used: set) -> str:
    for _ in range(100):
        name = pascal_name(random.choice(words)) + pascal_name(random.choice(words)) + suffix
        if name not in used:
            used.add(name)
            return name
    fallback = f"Auto{len(used)}{suffix}"
    used.add(fallback)
    return fallback


def random_fields(words: List[str], min_fields: int, max_fields: int) -> List[Dict[str, str]]:
    field_count = random.randint(min_fields, max_fields)
    used = set()
    fields: List[Dict[str, str]] = []
    while len(fields) < field_count:
        field_name = camel_name(random.choice(words))
        if not field_name or field_name in used:
            continue
        used.add(field_name)
        fields.append({"name": field_name, "type": random.choice(BASIC_TYPES)})
    return fields


def random_view_fields(
    words: List[str],
    min_fields: int,
    max_fields: int,
    uikit_ratio: float,
) -> List[Dict[str, object]]:
    field_count = random.randint(min_fields, max_fields)
    used = set()
    fields: List[Dict[str, object]] = []
    while len(fields) < field_count:
        field_name = camel_name(random.choice(words))
        if not field_name or field_name in used:
            continue
        used.add(field_name)

        choose_uikit = random.random() < uikit_ratio
        field_type = random.choice(UIKIT_TYPES if choose_uikit else BASIC_TYPES)
        scope = "property" if random.random() < 0.8 else "local"
        expose = bool(scope == "property" and random.random() < 0.7)

        fields.append(
            {
                "name": field_name,
                "type": field_type,
                "scope": scope,
                "expose": expose,
            }
        )
    return fields


def random_vc_fields(
    words: List[str],
    view_class_names: List[str],
    min_fields: int,
    max_fields: int,
    uikit_ratio: float,
    min_view_refs: int,
    max_view_refs: int,
) -> List[Dict[str, object]]:
    field_count = random.randint(min_fields, max_fields)
    used = set()
    fields: List[Dict[str, object]] = []

    # Prefer creating references to generated custom views so VC wiring is meaningful.
    view_refs = view_class_names[:]
    random.shuffle(view_refs)
    target_view_refs = min(len(view_refs), max(min_view_refs, min(max_view_refs, field_count)))
    for view_name in view_refs[:target_view_refs]:
        base = view_name[:-4] if view_name.endswith("View") else view_name
        field_name = camel_name(base)
        if not field_name or field_name in used:
            continue
        used.add(field_name)
        fields.append(
            {
                "name": field_name,
                "type": "view_ref",
                "class": view_name,
                "scope": "property",
                "expose": True,
            }
        )
        if len(fields) >= field_count:
            return fields

    while len(fields) < field_count:
        field_name = camel_name(random.choice(words))
        if not field_name or field_name in used:
            continue
        used.add(field_name)

        choose_uikit = random.random() < uikit_ratio
        field_type = random.choice(UIKIT_TYPES if choose_uikit else BASIC_TYPES)
        # Basic data fields should usually be properties; local is more useful for UIKit temp views.
        if field_type in BASIC_TYPES:
            scope = "property"
        else:
            scope = "property" if random.random() < 0.75 else "local"
        expose = bool(scope == "property" and random.random() < 0.7)

        fields.append(
            {
                "name": field_name,
                "type": field_type,
                "scope": scope,
                "expose": expose,
            }
        )
    return fields


def has_field_type(fields: List[Dict[str, object]], target_type: str) -> bool:
    return any(str(item.get("type", "")) == target_type for item in fields)


def has_uikit_field(fields: List[Dict[str, object]]) -> bool:
    return any(str(item.get("type", "")) in UIKIT_TYPES for item in fields)


def ensure_vc_mixed_fields(
    vc_fields: List[Dict[str, object]],
    words: List[str],
    view_class_names: List[str],
) -> List[Dict[str, object]]:
    used_names = {str(i.get("name", "")) for i in vc_fields}
    result = vc_fields[:]

    if view_class_names and not has_field_type(result, "view_ref"):
        view_name = random.choice(view_class_names)
        base = view_name[:-4] if view_name.endswith("View") else view_name
        field_name = camel_name(base)
        if field_name in used_names:
            field_name = f"{field_name}Ref"
        used_names.add(field_name)
        result.append(
            {
                "name": field_name,
                "type": "view_ref",
                "class": view_name,
                "scope": "property",
                "expose": True,
            }
        )

    if not has_uikit_field(result):
        field_name = camel_name(random.choice(words))
        if field_name in used_names:
            field_name = f"{field_name}Ui"
        used_names.add(field_name)
        result.append(
            {
                "name": field_name,
                "type": random.choice(["UILabel", "UIButton", "UIImageView", "UITextField"]),
                "scope": "property",
                "expose": True,
            }
        )

    return result


def ensure_view_mixed_fields(
    view_node: Dict[str, object],
    words: List[str],
    all_view_names: List[str],
) -> Dict[str, object]:
    fields = list(view_node.get("fields", []))
    if not isinstance(fields, list):
        fields = []
    used_names = {str(i.get("name", "")) for i in fields if isinstance(i, dict)}

    if not has_uikit_field([f for f in fields if isinstance(f, dict)]):
        field_name = camel_name(random.choice(words))
        if field_name in used_names:
            field_name = f"{field_name}Ui"
        used_names.add(field_name)
        fields.append(
            {
                "name": field_name,
                "type": random.choice(["UILabel", "UIButton", "UIImageView", "UITextField"]),
                "scope": "property",
                "expose": True,
            }
        )

    view_node["fields"] = fields
    return view_node


def attach_view_custom_children(
    view_node: Dict[str, object],
    all_view_names: List[str],
    children_probability: float,
    children_max: int,
) -> Dict[str, object]:
    cur_name = str(view_node.get("classname", ""))
    candidates = [name for name in all_view_names if name != cur_name]
    if children_max <= 0 or not candidates or random.random() >= children_probability:
        view_node["children"] = []
        return view_node

    max_pick = min(children_max, len(candidates))
    if max_pick <= 0:
        view_node["children"] = []
        return view_node

    count = random.randint(1, max_pick)
    picked = random.sample(candidates, count)
    view_node["children"] = [
        {
            "classname": cls_name,
            "scope": "property" if random.random() < 0.7 else "local",
            "expose": False,
        }
        for cls_name in picked
    ]
    return view_node


def build_model_node(
    words: List[str],
    used_classes: set,
    min_fields: int,
    max_fields: int,
    depth: int,
    max_depth: int,
    max_children: int,
    force_child: bool = False,
) -> Dict:
    node = {
        "classname": unique_classname(words, "Model", used_classes),
        "fields": random_fields(words, min_fields, max_fields),
        "children": [],
    }
    if depth < max_depth:
        min_child = 1 if force_child and max_children > 0 else 0
        child_count = random.randint(min_child, max_children)
        for _ in range(child_count):
            node["children"].append(
                build_model_node(
                    words=words,
                    used_classes=used_classes,
                    min_fields=min_fields,
                    max_fields=max_fields,
                    depth=depth + 1,
                    max_depth=max_depth,
                    max_children=max_children,
                    force_child=False,
                )
            )
    return node


def build_config(
    words: List[str],
    view_count: int,
    model_count: int,
    min_fields: int,
    max_fields: int,
    max_depth: int,
    max_children: int,
    vc_min_fields: int,
    vc_max_fields: int,
    vc_uikit_ratio: float,
    vc_min_view_refs: int,
    vc_max_view_refs: int,
    view_uikit_ratio: float,
    view_children_probability: float,
    view_children_max: int,
) -> Dict:
    used_classes = set()

    vc = {"classname": unique_classname(words, "ViewController", used_classes), "fields": [], "view": [], "model": []}

    for _ in range(view_count):
        vc["view"].append(
            {
                "classname": unique_classname(words, "View", used_classes),
                "fields": random_view_fields(
                    words=words,
                    min_fields=min_fields,
                    max_fields=max_fields,
                    uikit_ratio=view_uikit_ratio,
                ),
            }
        )

    all_view_names = [v["classname"] for v in vc["view"]]
    vc["view"] = [
        ensure_view_mixed_fields(view_node=v, words=words, all_view_names=all_view_names)
        for v in vc["view"]
    ]
    vc["view"] = [
        attach_view_custom_children(
            view_node=v,
            all_view_names=all_view_names,
            children_probability=view_children_probability,
            children_max=view_children_max,
        )
        for v in vc["view"]
    ]

    vc["fields"] = random_vc_fields(
        words=words,
        view_class_names=[v["classname"] for v in vc["view"]],
        min_fields=vc_min_fields,
        max_fields=vc_max_fields,
        uikit_ratio=vc_uikit_ratio,
        min_view_refs=vc_min_view_refs,
        max_view_refs=vc_max_view_refs,
    )
    vc["fields"] = ensure_vc_mixed_fields(
        vc_fields=vc["fields"],
        words=words,
        view_class_names=[v["classname"] for v in vc["view"]],
    )

    for _ in range(model_count):
        vc["model"].append(
            build_model_node(
                words=words,
                used_classes=used_classes,
                min_fields=min_fields,
                max_fields=max_fields,
                depth=1,
                max_depth=max_depth,
                max_children=max_children,
                force_child=max_depth > 1,
            )
        )

    return {"VC": vc}


def load_config(path: str) -> Dict[str, object]:
    if not path or not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, dict) else {}


def apply_config_defaults(args: argparse.Namespace, config: Dict[str, object]) -> None:
    provided = set()
    for token in sys.argv[1:]:
        if token.startswith("--"):
            key = token.lstrip("-").split("=", 1)[0].replace("-", "_")
            provided.add(key)

    for k, v in config.items():
        if not hasattr(args, k):
            continue
        if k in provided:
            continue
        setattr(args, k, v)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate random VC/View/Model JSON structure")
    parser.add_argument(
        "--config",
        default="main/occlass/config/structure_generator_config.json",
        help="External config JSON path. CLI args override config values.",
    )
    parser.add_argument("--out", default="main/occlass/oc_structure.json", help="Output JSON path")
    parser.add_argument("--word-file", default="word1k.txt", help="Word list path")
    parser.add_argument("--views", type=int, default=2, help="Number of view nodes")
    parser.add_argument("--models", type=int, default=2, help="Number of model root nodes")
    parser.add_argument("--min-fields", type=int, default=2, help="Min random fields per node")
    parser.add_argument("--max-fields", type=int, default=5, help="Max random fields per node")
    parser.add_argument("--max-depth", type=int, default=2, help="Max model depth (>=1)")
    parser.add_argument("--max-children", type=int, default=2, help="Max children per model node")
    parser.add_argument("--vc-min-fields", type=int, default=3, help="Min VC fields")
    parser.add_argument("--vc-max-fields", type=int, default=7, help="Max VC fields")
    parser.add_argument("--vc-uikit-ratio", type=float, default=0.6, help="Chance VC field uses UIKit type (0~1)")
    parser.add_argument("--vc-min-view-refs", type=int, default=1, help="Min custom view_ref fields in VC")
    parser.add_argument("--vc-max-view-refs", type=int, default=3, help="Max custom view_ref fields in VC")
    parser.add_argument("--view-uikit-ratio", type=float, default=0.6, help="Chance View field uses UIKit type (0~1)")
    parser.add_argument("--view-children-probability", type=float, default=0.5, help="Chance each view gets children block (0~1)")
    parser.add_argument("--view-children-max", type=int, default=2, help="Max children count when children block is generated")
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    args = parser.parse_args()

    cfg = load_config(args.config)
    apply_config_defaults(args, cfg)

    if args.seed is not None:
        random.seed(args.seed)
    if args.views < 0 or args.models < 0:
        raise ValueError("--views and --models must be >= 0")
    if args.min_fields <= 0 or args.max_fields < args.min_fields:
        raise ValueError("invalid field count range")
    if args.max_depth < 1:
        raise ValueError("--max-depth must be >= 1")
    if args.max_children < 0:
        raise ValueError("--max-children must be >= 0")
    if args.vc_min_fields <= 0 or args.vc_max_fields < args.vc_min_fields:
        raise ValueError("invalid VC field count range")
    if args.vc_uikit_ratio < 0 or args.vc_uikit_ratio > 1:
        raise ValueError("--vc-uikit-ratio must be in [0, 1]")
    if args.vc_min_view_refs < 0 or args.vc_max_view_refs < args.vc_min_view_refs:
        raise ValueError("invalid VC view_ref range")
    if args.view_uikit_ratio < 0 or args.view_uikit_ratio > 1:
        raise ValueError("--view-uikit-ratio must be in [0, 1]")
    if args.view_children_probability < 0 or args.view_children_probability > 1:
        raise ValueError("--view-children-probability must be in [0, 1]")
    if args.view_children_max < 0:
        raise ValueError("--view-children-max must be >= 0")

    words = load_words(args.word_file)
    payload = build_config(
        words=words,
        view_count=args.views,
        model_count=args.models,
        min_fields=args.min_fields,
        max_fields=args.max_fields,
        max_depth=args.max_depth,
        max_children=args.max_children,
        vc_min_fields=args.vc_min_fields,
        vc_max_fields=args.vc_max_fields,
        vc_uikit_ratio=args.vc_uikit_ratio,
        vc_min_view_refs=args.vc_min_view_refs,
        vc_max_view_refs=args.vc_max_view_refs,
        view_uikit_ratio=args.view_uikit_ratio,
        view_children_probability=args.view_children_probability,
        view_children_max=args.view_children_max,
    )

    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[ok] generated json: {args.out}")


if __name__ == "__main__":
    main()

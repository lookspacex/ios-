import os
import re
from typing import Any, Dict, List, Optional, Tuple

from type_registry import TypeRegistry, default_memory_for_objc_type


def sanitize_identifier(raw: str) -> str:
    token = re.sub(r"[^a-zA-Z0-9_]", "", raw.strip())
    if not token:
        return "field"
    if token[0].isdigit():
        token = f"f{token}"
    return token


def property_line(name: str, objc_type: str, memory: str) -> str:
    safe_memory = memory if memory in {"assign", "copy", "strong", "weak"} else default_memory_for_objc_type(objc_type)
    return f"@property (nonatomic, {safe_memory}) {objc_type} {name};"


def render_expr(text: str, var_expr: str, field_name: str, class_name: str) -> str:
    return (
        text.replace("$name", var_expr)
        .replace("$field", field_name)
        .replace("$class", class_name)
    )


class OCViewControllerGenerator:
    def __init__(self, out_dir: str = "VC", registry_path: str = "", seed: Optional[int] = None) -> None:
        self.out_dir = out_dir
        self.type_registry = TypeRegistry.from_file(registry_path, seed=seed)
        os.makedirs(out_dir, exist_ok=True)

    def _build_meta_for_field(self, item: Dict[str, Any], view_classes: set) -> Dict[str, Any]:
        name = sanitize_identifier(str(item.get("name", "")))
        type_token = str(item.get("type", "")).strip()
        class_name = str(item.get("class", "")).strip()
        if not name or not type_token:
            return {}

        lower_token = type_token.lower()
        scope = str(item.get("scope", "property")).strip().lower()
        if scope not in {"property", "local"}:
            scope = "property"
        expose = bool(item.get("expose", scope == "property"))

        entry: Dict[str, Any] = {
            "name": name,
            "source_type": type_token,
            "raw_field": item,
            "scope": scope,
            "expose": expose,
            "children": [],
        }

        if lower_token == "view_ref":
            if not class_name:
                raise ValueError(f"VC field '{name}' uses view_ref but missing class")
            if class_name not in view_classes:
                raise ValueError(f"VC field '{name}' references unknown view class '{class_name}'")
            entry["objc_type"] = f"{class_name} *"
            entry["memory"] = "strong"
            entry["ref_class"] = class_name
            entry["init"] = item.get("init", f"[[{class_name} alloc] init]")
            entry["setup"] = item.get("setup", [])
            entry["auto_create"] = bool(item.get("auto_create", True))
        elif lower_token == "model_ref":
            if not class_name:
                raise ValueError(f"VC field '{name}' uses model_ref but missing class")
            entry["objc_type"] = f"{class_name} *"
            entry["memory"] = "strong"
            entry["ref_class"] = class_name
            entry["init"] = item.get("init", "")
            entry["setup"] = item.get("setup", [])
            entry["auto_create"] = bool(item.get("auto_create", False))
        else:
            type_cfg = self.type_registry.resolve(type_token)
            if not type_cfg:
                raise ValueError(f"Unsupported VC field type '{type_token}' for field '{name}'")
            objc_type = str(type_cfg.get("objc_type", "")).strip()
            if not objc_type:
                raise ValueError(f"Type '{type_token}' missing objc_type in registry")
            variant = self.type_registry.choose_variant(type_cfg, item)
            entry["objc_type"] = objc_type
            entry["memory"] = str(item.get("memory", type_cfg.get("memory", default_memory_for_objc_type(objc_type))))
            entry["init"] = str(item.get("init", variant.get("init", ""))).strip()
            setup = item.get("setup", variant.get("setup", []))
            entry["setup"] = setup if isinstance(setup, list) else []
            entry["auto_create"] = bool(item.get("auto_create", bool(entry["init"])))

        children = item.get("children", [])
        if isinstance(children, list):
            for child in children:
                if not isinstance(child, dict):
                    continue
                child_meta = self._build_meta_for_field(child, view_classes)
                if child_meta:
                    entry["children"].append(child_meta)
        return entry

    def _normalize_fields(self, fields: List[Dict[str, Any]], view_classes: List[str]) -> List[Dict[str, Any]]:
        known_views = set(view_classes)
        result: List[Dict[str, Any]] = []
        for item in fields:
            if not isinstance(item, dict):
                continue
            meta = self._build_meta_for_field(item, known_views)
            if meta:
                result.append(meta)
        return result

    def _walk_fields(self, fields_meta: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        all_fields: List[Dict[str, Any]] = []
        stack = fields_meta[:]
        while stack:
            cur = stack.pop(0)
            all_fields.append(cur)
            stack[0:0] = cur.get("children", [])
        return all_fields

    def _build_imports(self, view_classes: List[str], model_classes: List[str], fields_meta: List[Dict[str, Any]]) -> str:
        custom_refs = []
        for item in self._walk_fields(fields_meta):
            ref_class = item.get("ref_class")
            if ref_class:
                custom_refs.append(ref_class)
        imports = [f'#import "{name}.h"' for name in sorted(set(view_classes + model_classes + custom_refs))]
        return "\n".join(imports)

    def _build_forward_declarations(self, fields_meta: List[Dict[str, Any]]) -> str:
        refs = set()
        for item in self._walk_fields(fields_meta):
            ref_class = str(item.get("ref_class", "")).strip()
            if ref_class:
                refs.add(ref_class)
        return "\n".join(f"@class {name};" for name in sorted(refs))

    def _split_properties(self, fields_meta: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        public_props: List[Dict[str, Any]] = []
        private_props: List[Dict[str, Any]] = []
        for item in self._walk_fields(fields_meta):
            if item.get("scope") != "property":
                continue
            if item.get("expose", True):
                public_props.append(item)
            else:
                private_props.append(item)
        return public_props, private_props

    def _default_height(self, source_type: str) -> float:
        if source_type == "view_ref":
            return 68.0
        if source_type == "UILabel":
            return 28.0
        if source_type == "UIButton":
            return 40.0
        if source_type == "UIImageView":
            return 88.0
        return 36.0

    def _emit_field_setup(
        self,
        item: Dict[str, Any],
        class_name: str,
        parent_expr: str,
        lines: List[str],
        state: Dict[str, float],
        consumed_view_refs: set,
    ) -> None:
        if not item.get("auto_create", False):
            return
        init_expr = str(item.get("init", "")).strip()
        if not init_expr:
            return

        name = item["name"]
        source_type_raw = str(item.get("source_type", "")).strip()
        source_type = source_type_raw.lower()
        scope = str(item.get("scope", "property")).lower()
        is_ui_view_field = source_type == "view_ref" or source_type_raw.startswith("UI")

        if scope == "property":
            var_expr = f"self.{name}"
            lines.append(f"    {var_expr} = {render_expr(init_expr, var_expr, name, class_name)};")
        else:
            objc_type = str(item.get("objc_type", "id"))
            local_name = name
            var_expr = local_name
            lines.append(f"    {objc_type}{local_name} = {render_expr(init_expr, local_name, name, class_name)};")

        if source_type == "view_ref":
            consumed_view_refs.add(item.get("ref_class", ""))

        if source_type != "model_ref" and is_ui_view_field:
            add_to = str(item.get("raw_field", {}).get("add_to", parent_expr)).strip() or parent_expr
            lines.append(f"    [{add_to} addSubview:{var_expr}];")

        frame = str(item.get("raw_field", {}).get("frame", "")).strip()
        if frame and is_ui_view_field:
            lines.append(f"    {var_expr}.frame = {frame};")
        elif is_ui_view_field:
            h = self._default_height(source_type_raw if source_type != "view_ref" else "view_ref")
            y = state["y"]
            lines.append(
                f"    {var_expr}.frame = CGRectMake(16, {y:.1f}, self.view.bounds.size.width - 32, {h:.1f});"
            )
            state["y"] = y + h + 12.0

        constraints = item.get("raw_field", {}).get("constraints", [])
        if isinstance(constraints, list):
            for c in constraints:
                lines.append(f"    {render_expr(str(c), var_expr, name, class_name)}")
        for setup_line in item.get("setup", []):
            lines.append(f"    {render_expr(str(setup_line), var_expr, name, class_name)}")

        for child in item.get("children", []):
            self._emit_field_setup(child, class_name, var_expr, lines, state, consumed_view_refs)

    def _build_setup_lines(self, view_classes: List[str], fields_meta: List[Dict[str, Any]], class_name: str) -> str:
        lines: List[str] = []
        consumed_view_refs = set()
        state = {"y": 108.0}

        for item in fields_meta:
            self._emit_field_setup(
                item=item,
                class_name=class_name,
                parent_expr="self.view",
                lines=lines,
                state=state,
                consumed_view_refs=consumed_view_refs,
            )

        extra_views = [name for name in view_classes if name not in consumed_view_refs]
        for view_name in extra_views:
            var_name = view_name[:1].lower() + view_name[1:]
            lines.append(f"    {view_name} *{var_name} = [[{view_name} alloc] init];")
            lines.append(f"    [self.view addSubview:{var_name}];")
            lines.append(
                f"    {var_name}.frame = CGRectMake(16, {state['y']:.1f}, self.view.bounds.size.width - 32, 68);"
            )
            state["y"] += 80.0
        return "\n".join(lines)

    def generate_h_file(self, class_name: str, fields_meta: List[Dict[str, Any]]) -> str:
        public_props, _ = self._split_properties(fields_meta)
        properties = "\n".join(
            property_line(item["name"], item["objc_type"], str(item.get("memory", "strong")))
            for item in public_props
        )
        forward_decls = self._build_forward_declarations(fields_meta)
        if forward_decls:
            forward_decls = f"{forward_decls}\n\n"
        return f"""#import <UIKit/UIKit.h>

NS_ASSUME_NONNULL_BEGIN

{forward_decls}@interface {class_name} : UIViewController
{properties}

@end

NS_ASSUME_NONNULL_END
"""

    def _build_private_extension(self, class_name: str, fields_meta: List[Dict[str, Any]]) -> str:
        _, private_props = self._split_properties(fields_meta)
        if not private_props:
            return ""
        lines = "\n".join(
            property_line(item["name"], item["objc_type"], str(item.get("memory", "strong")))
            for item in private_props
        )
        return f"""@interface {class_name} ()
{lines}
@end

"""

    def generate_m_file(
        self,
        class_name: str,
        view_classes: List[str],
        model_classes: List[str],
        fields_meta: List[Dict[str, Any]],
    ) -> str:
        imports = self._build_imports(view_classes, model_classes, fields_meta)
        private_ext = self._build_private_extension(class_name, fields_meta)
        setup_lines = self._build_setup_lines(view_classes, fields_meta, class_name)
        if setup_lines:
            setup_lines = f"{setup_lines}\n"
        return f"""#import "{class_name}.h"
{imports}

{private_ext}@implementation {class_name}

- (void)viewDidLoad {{
    [super viewDidLoad];
    self.view.backgroundColor = [UIColor whiteColor];
{setup_lines}}}

@end
"""

    def save_files(
        self,
        class_name: str,
        view_classes: List[str] = None,
        model_classes: List[str] = None,
        fields: List[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        view_classes = view_classes or []
        model_classes = model_classes or []
        fields = fields or []
        fields_meta = self._normalize_fields(fields, view_classes)

        h_path = os.path.join(self.out_dir, f"{class_name}.h")
        m_path = os.path.join(self.out_dir, f"{class_name}.m")
        with open(h_path, "w", encoding="utf-8") as f:
            f.write(self.generate_h_file(class_name, fields_meta))
        with open(m_path, "w", encoding="utf-8") as f:
            f.write(self.generate_m_file(class_name, view_classes, model_classes, fields_meta))
        print(f"[ok] generated vc: {h_path}")
        print(f"[ok] generated vc: {m_path}")
        return {"header": h_path, "implementation": m_path}

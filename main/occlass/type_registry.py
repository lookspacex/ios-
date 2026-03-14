import json
import os
import random
from typing import Any, Dict, List, Optional


def default_memory_for_objc_type(objc_type: str) -> str:
    assign_types = {"NSInteger", "NSUInteger", "CGFloat", "double", "BOOL", "long", "long long", "int64_t", "uint64_t"}
    copy_types = {"NSString *", "NSArray *", "NSDictionary *", "NSData *", "NSSet *"}
    if objc_type in assign_types:
        return "assign"
    if objc_type in copy_types:
        return "copy"
    return "strong"


def _normalize_registry_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    normalized: Dict[str, Any] = {}
    for key, value in payload.items():
        if isinstance(value, dict):
            normalized[key] = value
            normalized[key.lower()] = value
    return normalized


class TypeRegistry:
    def __init__(self, registry_data: Dict[str, Any], seed: Optional[int] = None) -> None:
        self.registry = _normalize_registry_payload(registry_data)
        self.rng = random.Random(seed)

    @classmethod
    def from_file(cls, path: str = "", seed: Optional[int] = None) -> "TypeRegistry":
        payload: Dict[str, Any] = {}
        if path and os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                payload = json.load(f)
        return cls(payload, seed=seed)

    def resolve(self, type_token: str) -> Optional[Dict[str, Any]]:
        return self.registry.get(type_token) or self.registry.get(type_token.lower())

    def choose_variant(self, type_cfg: Dict[str, Any], field_cfg: Dict[str, Any]) -> Dict[str, Any]:
        variants = type_cfg.get("variants")
        if not isinstance(variants, list) or not variants:
            return {"init": type_cfg.get("init", ""), "setup": type_cfg.get("setup", [])}

        wanted_variant = str(field_cfg.get("variant", "")).strip()
        if wanted_variant:
            for item in variants:
                if isinstance(item, dict) and str(item.get("id", "")).strip() == wanted_variant:
                    return item
            raise ValueError(f"Unknown variant '{wanted_variant}' for type '{field_cfg.get('type')}'")

        pick = str(type_cfg.get("pick", "first")).strip().lower()
        if pick == "random":
            return self.rng.choice([v for v in variants if isinstance(v, dict)])
        if pick == "weighted_random":
            choices = [v for v in variants if isinstance(v, dict)]
            weights: List[float] = []
            for item in choices:
                try:
                    weight = float(item.get("weight", 1))
                except Exception:
                    weight = 1.0
                weights.append(max(weight, 0.0))
            if sum(weights) <= 0:
                return choices[0]
            return self.rng.choices(choices, weights=weights, k=1)[0]
        if pick == "by_name_hash":
            choices = [v for v in variants if isinstance(v, dict)]
            key = str(field_cfg.get("name", "field"))
            idx = abs(hash(key)) % len(choices)
            return choices[idx]
        return next((v for v in variants if isinstance(v, dict)), {})


def render_template(text: str, field_name: str, class_name: str = "") -> str:
    return (
        text.replace("$name", f"self.{field_name}")
        .replace("$field", field_name)
        .replace("$class", class_name)
    )

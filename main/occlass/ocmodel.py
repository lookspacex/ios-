import argparse
import json
import os
import random
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


TYPE_MAP = {
    "string": "NSString *",
    "mutable_string": "NSMutableString *",
    "number": "NSNumber *",
    "nsnumber": "NSNumber *",
    "int": "NSInteger",
    "long": "long",
    "long_long": "long long",
    "uint": "NSUInteger",
    "int64": "int64_t",
    "uint64": "uint64_t",
    "float": "CGFloat",
    "double": "double",
    "bool": "BOOL",
    "array": "NSArray *",
    "mutable_array": "NSMutableArray *",
    "dict": "NSDictionary *",
    "mutable_dict": "NSMutableDictionary *",
    "set": "NSSet *",
    "mutable_set": "NSMutableSet *",
    "data": "NSData *",
    "mutable_data": "NSMutableData *",
    "date": "NSDate *",
    "url": "NSURL *",
    "error": "NSError *",
    "value": "NSValue *",
    "id": "id",
}

TYPE_ALIASES = {
    "str": "string",
    "nsstring": "string",
    "mutablestring": "mutable_string",
    "integer": "int",
    "nsinteger": "int",
    "boolean": "bool",
    "nsbool": "bool",
    "numberic": "number",
    "longlong": "long_long",
    "ulong": "uint",
    "unsigned": "uint",
    "uinteger": "uint",
    "nsuinteger": "uint",
    "cgfloat": "float",
    "list": "array",
    "nsarray": "array",
    "mutablearray": "mutable_array",
    "dictionary": "dict",
    "nsdictionary": "dict",
    "mutabledictionary": "mutable_dict",
    "nsset": "set",
    "mutableset": "mutable_set",
    "nsdata": "data",
    "mutabledata": "mutable_data",
    "nsdate": "date",
    "nsurl": "url",
    "nserror": "error",
    "nsvalue": "value",
}

RANDOM_TYPE_POOL = [
    "string",
    "number",
    "int",
    "uint",
    "float",
    "double",
    "bool",
    "array",
    "dict",
    "data",
    "date",
    "url",
]

DEFAULT_FIELD_POOL = [
    "name",
    "title",
    "identifier",
    "status",
    "message",
    "count",
    "score",
    "enabled",
    "items",
    "meta",
]


def normalize_type_token(type_name: str) -> str:
    token = type_name.strip().lower()
    return TYPE_ALIASES.get(token, token)


def infer_objc_type(value: Any) -> str:
    if isinstance(value, bool):
        return "BOOL"
    if isinstance(value, int):
        return "NSInteger"
    if isinstance(value, float):
        return "double"
    if isinstance(value, list):
        return "NSArray *"
    if isinstance(value, dict):
        return "NSDictionary *"
    if value is None:
        return "id"
    if isinstance(value, str):
        value_strip = value.strip()
        if re.fullmatch(r"^-?\d+(\.\d+)?$", value_strip):
            return "NSNumber *"
        if re.match(r"^\d{4}-\d{2}-\d{2}", value_strip):
            return "NSDate *"
        if value_strip.startswith("http://") or value_strip.startswith("https://"):
            return "NSURL *"
    return "NSString *"


def sanitize_identifier(raw: str) -> str:
    token = re.sub(r"[^a-zA-Z0-9_]", "", raw.strip())
    if not token:
        return "field"
    if token[0].isdigit():
        token = f"f{token}"
    return token


def to_lower_camel(word: str) -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", " ", word).strip()
    if not clean:
        return "field"
    parts = clean.split()
    first = parts[0].lower()
    rest = "".join(p.capitalize() for p in parts[1:])
    return sanitize_identifier(first + rest)


def to_class_name(word: str, prefix: str = "") -> str:
    clean = re.sub(r"[^a-zA-Z0-9]+", " ", word).strip()
    if not clean:
        base = "AutoModel"
    else:
        base = "".join(p.capitalize() for p in clean.split()) + "Model"
    return f"{prefix}{base}"


def parse_fields_from_string(fields_raw: str) -> List[Tuple[str, str]]:
    result: List[Tuple[str, str]] = []
    for item in fields_raw.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError(f"Invalid field definition: {item}")
        name, type_name = item.split(":", 1)
        name = sanitize_identifier(name)
        type_token = normalize_type_token(type_name)
        objc_type = TYPE_MAP.get(type_token)
        if not objc_type:
            raise ValueError(f"Unsupported type '{type_name.strip()}' for field '{name}'")
        result.append((name, objc_type))
    return result


def parse_fields_from_json(json_path: str) -> List[Tuple[str, str]]:
    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("JSON root must be an object")
    fields: List[Tuple[str, str]] = []
    for key, value in data.items():
        fields.append((sanitize_identifier(str(key)), infer_objc_type(value)))
    return fields


def load_words(path: str) -> List[str]:
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        words = [line.strip() for line in f if line.strip()]
    return words


def dedup_fields(fields: List[Tuple[str, str]]) -> List[Tuple[str, str]]:
    merged: Dict[str, str] = {}
    for name, objc_type in fields:
        merged[name] = objc_type
    return list(merged.items())


def random_fields(word_pool: List[str], min_fields: int, max_fields: int) -> List[Tuple[str, str]]:
    if min_fields <= 0 or max_fields < min_fields:
        raise ValueError("Invalid field count range")
    count = random.randint(min_fields, max_fields)
    local_pool = [to_lower_camel(w) for w in word_pool if w.strip()] or DEFAULT_FIELD_POOL[:]
    used = set()
    fields: List[Tuple[str, str]] = []
    while len(fields) < count:
        candidate = random.choice(local_pool)
        if candidate in used:
            continue
        used.add(candidate)
        type_token = random.choice(RANDOM_TYPE_POOL)
        fields.append((candidate, TYPE_MAP[type_token]))
    return fields


def property_line(name: str, objc_type: str) -> str:
    assign_types = {
        "NSInteger",
        "NSUInteger",
        "CGFloat",
        "double",
        "BOOL",
        "long",
        "long long",
        "int64_t",
        "uint64_t",
    }
    copy_types = {"NSString *", "NSArray *", "NSDictionary *", "NSSet *", "NSData *"}

    if objc_type in assign_types:
        return f"@property (nonatomic, assign) {objc_type} {name};"
    if objc_type == "id":
        return f"@property (nonatomic, strong) id {name};"
    if objc_type in copy_types:
        return f"@property (nonatomic, copy) {objc_type} {name};"
    return f"@property (nonatomic, strong) {objc_type} {name};"


def parser_block(name: str, objc_type: str) -> str:
    key = f'@"{name}"'
    prefix = (
        f"    id value_{name} = dictionary[{key}];\n"
        f"    if (value_{name} == nil || value_{name} == [NSNull null]) {{\n"
        f"        // skip null\n"
        f"    }} else {{\n"
    )
    suffix = "    }\n"
    if objc_type == "NSInteger":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(integerValue)]) {{ self.{name} = [value_{name} integerValue]; }}\n" + suffix
    if objc_type == "NSUInteger":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(unsignedIntegerValue)]) {{ self.{name} = [value_{name} unsignedIntegerValue]; }}\n" + suffix
    if objc_type == "long":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(longValue)]) {{ self.{name} = [value_{name} longValue]; }}\n" + suffix
    if objc_type == "long long":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(longLongValue)]) {{ self.{name} = [value_{name} longLongValue]; }}\n" + suffix
    if objc_type == "int64_t":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(longLongValue)]) {{ self.{name} = (int64_t)[value_{name} longLongValue]; }}\n" + suffix
    if objc_type == "uint64_t":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(unsignedLongLongValue)]) {{ self.{name} = (uint64_t)[value_{name} unsignedLongLongValue]; }}\n" + suffix
    if objc_type == "CGFloat":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(doubleValue)]) {{ self.{name} = (CGFloat)[value_{name} doubleValue]; }}\n" + suffix
    if objc_type == "double":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(doubleValue)]) {{ self.{name} = [value_{name} doubleValue]; }}\n" + suffix
    if objc_type == "BOOL":
        return prefix + f"        if ([value_{name} respondsToSelector:@selector(boolValue)]) {{ self.{name} = [value_{name} boolValue]; }}\n" + suffix
    if objc_type == "NSString *":
        return (
            prefix
            + f"        if ([value_{name} isKindOfClass:[NSString class]]) {{ self.{name} = value_{name}; }}\n"
            + f"        else if ([value_{name} respondsToSelector:@selector(stringValue)]) {{ self.{name} = [value_{name} stringValue]; }}\n"
            + suffix
        )
    if objc_type == "NSMutableString *":
        return (
            prefix
            + f"        if ([value_{name} isKindOfClass:[NSString class]]) {{ self.{name} = [value_{name} mutableCopy]; }}\n"
            + f"        else if ([value_{name} respondsToSelector:@selector(stringValue)]) {{ self.{name} = [[value_{name} stringValue] mutableCopy]; }}\n"
            + suffix
        )
    if objc_type == "NSNumber *":
        return (
            prefix
            + f"        if ([value_{name} isKindOfClass:[NSNumber class]]) {{ self.{name} = value_{name}; }}\n"
            + f"        else if ([value_{name} isKindOfClass:[NSString class]]) {{ self.{name} = @([value_{name} doubleValue]); }}\n"
            + suffix
        )
    if objc_type == "NSArray *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSArray class]]) {{ self.{name} = value_{name}; }}\n" + suffix
    if objc_type == "NSMutableArray *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSArray class]]) {{ self.{name} = [value_{name} mutableCopy]; }}\n" + suffix
    if objc_type == "NSDictionary *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSDictionary class]]) {{ self.{name} = value_{name}; }}\n" + suffix
    if objc_type == "NSMutableDictionary *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSDictionary class]]) {{ self.{name} = [value_{name} mutableCopy]; }}\n" + suffix
    if objc_type == "NSSet *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSSet class]]) {{ self.{name} = value_{name}; }}\n        else if ([value_{name} isKindOfClass:[NSArray class]]) {{ self.{name} = [NSSet setWithArray:value_{name}]; }}\n" + suffix
    if objc_type == "NSMutableSet *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSSet class]]) {{ self.{name} = [value_{name} mutableCopy]; }}\n        else if ([value_{name} isKindOfClass:[NSArray class]]) {{ self.{name} = [NSMutableSet setWithArray:value_{name}]; }}\n" + suffix
    if objc_type == "NSData *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSData class]]) {{ self.{name} = value_{name}; }}\n        else if ([value_{name} isKindOfClass:[NSString class]]) {{ self.{name} = [value_{name} dataUsingEncoding:NSUTF8StringEncoding]; }}\n" + suffix
    if objc_type == "NSMutableData *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSData class]]) {{ self.{name} = [value_{name} mutableCopy]; }}\n        else if ([value_{name} isKindOfClass:[NSString class]]) {{ self.{name} = [[value_{name} dataUsingEncoding:NSUTF8StringEncoding] mutableCopy]; }}\n" + suffix
    if objc_type == "NSDate *":
        return prefix + f"        self.{name} = [[self class] cdx_dateFromRawValue:value_{name}];\n" + suffix
    if objc_type == "NSURL *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSURL class]]) {{ self.{name} = value_{name}; }}\n        else if ([value_{name} isKindOfClass:[NSString class]]) {{ self.{name} = [NSURL URLWithString:value_{name}]; }}\n" + suffix
    if objc_type == "NSError *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSError class]]) {{ self.{name} = value_{name}; }}\n" + suffix
    if objc_type == "NSValue *":
        return prefix + f"        if ([value_{name} isKindOfClass:[NSValue class]]) {{ self.{name} = value_{name}; }}\n" + suffix
    return prefix + f"        self.{name} = value_{name};\n" + suffix


def generate_h(class_name: str, fields: List[Tuple[str, str]]) -> str:
    properties = "\n".join(property_line(name, objc_type) for name, objc_type in fields)
    return f"""#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

@interface {class_name} : NSObject
{properties}

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary;
- (instancetype)initWithDictionary:(NSDictionary *)dictionary;

@end

NS_ASSUME_NONNULL_END
"""


def generate_m(class_name: str, fields: List[Tuple[str, str]]) -> str:
    parse_code = "".join(parser_block(name, objc_type) for name, objc_type in fields)
    helper = ""
    has_date = any(objc_type == "NSDate *" for _, objc_type in fields)
    if has_date:
        helper = """
+ (NSDate *)cdx_dateFromRawValue:(id)raw {
    if ([raw isKindOfClass:[NSDate class]]) {
        return raw;
    }
    if ([raw respondsToSelector:@selector(doubleValue)]) {
        NSTimeInterval ts = [raw doubleValue];
        if (ts > 1000000000000.0) {
            ts = ts / 1000.0; // milliseconds
        }
        if (ts > 0) {
            return [NSDate dateWithTimeIntervalSince1970:ts];
        }
    }
    if ([raw isKindOfClass:[NSString class]]) {
        static NSDateFormatter *formatter = nil;
        static dispatch_once_t onceToken;
        dispatch_once(&onceToken, ^{
            formatter = [[NSDateFormatter alloc] init];
            formatter.locale = [NSLocale localeWithLocaleIdentifier:@"en_US_POSIX"];
            formatter.timeZone = [NSTimeZone timeZoneForSecondsFromGMT:0];
        });
        NSArray<NSString *> *formats = @[
            @"yyyy-MM-dd'T'HH:mm:ss.SSS'Z'",
            @"yyyy-MM-dd'T'HH:mm:ss'Z'",
            @"yyyy-MM-dd HH:mm:ss",
            @"yyyy-MM-dd"
        ];
        for (NSString *fmt in formats) {
            formatter.dateFormat = fmt;
            NSDate *date = [formatter dateFromString:raw];
            if (date) {
                return date;
            }
        }
    }
    return nil;
}
"""
    return f"""#import "{class_name}.h"

@implementation {class_name}

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary {{
    return [[self alloc] initWithDictionary:dictionary];
}}

- (instancetype)initWithDictionary:(NSDictionary *)dictionary {{
    self = [super init];
    if (self) {{
{parse_code}    }}
    return self;
}}
{helper}

@end
"""


def write_model_files(class_name: str, out_dir: str, fields: List[Tuple[str, str]]) -> Tuple[str, str]:
    os.makedirs(out_dir, exist_ok=True)
    h_path = os.path.join(out_dir, f"{class_name}.h")
    m_path = os.path.join(out_dir, f"{class_name}.m")
    with open(h_path, "w", encoding="utf-8") as h_file:
        h_file.write(generate_h(class_name, fields))
    with open(m_path, "w", encoding="utf-8") as m_file:
        m_file.write(generate_m(class_name, fields))
    print(f"[ok] generated: {h_path}")
    print(f"[ok] generated: {m_path}")
    return h_path, m_path


def make_manifest_entry(class_name: str, h_path: str, m_path: str, fields: List[Tuple[str, str]]) -> Dict[str, Any]:
    field_items = [
        {"property": name, "objc_type": objc_type, "json_key": name}
        for name, objc_type in fields
    ]
    return {
        "class_name": class_name,
        "header": h_path,
        "implementation": m_path,
        "json_to_property": {name: name for name, _ in fields},
        "fields": field_items,
    }


def update_manifest(manifest_path: str, out_dir: str, entries: List[Dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(manifest_path) or ".", exist_ok=True)
    payload: Dict[str, Any] = {}
    if os.path.exists(manifest_path):
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
        except Exception:
            payload = {}
    models = payload.get("models", [])
    by_class = {
        item.get("class_name"): item
        for item in models
        if isinstance(item, dict) and item.get("class_name")
    }
    for entry in entries:
        by_class[entry["class_name"]] = entry

    payload = {
        "updated_at": datetime.utcnow().isoformat() + "Z",
        "out_dir": out_dir,
        "models": sorted(by_class.values(), key=lambda x: x["class_name"]),
    }
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"[ok] manifest updated: {manifest_path}")


def generate_one_model(class_name: str, out_dir: str, fields: List[Tuple[str, str]]) -> Dict[str, Any]:
    final_fields = dedup_fields(fields)
    h_path, m_path = write_model_files(class_name, out_dir, final_fields)
    return make_manifest_entry(class_name, h_path, m_path, final_fields)


class OCModelGenerator:
    """Generate Objective-C model classes and keep registry metadata in sync."""

    def __init__(self, out_dir: str = "Model", manifest_path: str = "") -> None:
        self.out_dir = out_dir
        self.manifest_path = manifest_path or os.path.join(out_dir, "model_registry.json")

    def build_fields_from_defs(self, field_defs: List[Dict[str, Any]]) -> List[Tuple[str, str]]:
        fields: List[Tuple[str, str]] = []
        for item in field_defs:
            name = sanitize_identifier(str(item.get("name", "")))
            type_token = normalize_type_token(str(item.get("type", "")).strip())
            objc_type = TYPE_MAP.get(type_token)
            if not name:
                continue
            if not objc_type:
                raise ValueError(f"Unsupported type '{item.get('type')}' for field '{name}'")
            fields.append((name, objc_type))
        return fields

    def generate_model(self, class_name: str, fields: List[Tuple[str, str]]) -> Dict[str, Any]:
        return generate_one_model(class_name=class_name, out_dir=self.out_dir, fields=fields)

    def generate_model_from_field_defs(self, class_name: str, field_defs: List[Dict[str, Any]]) -> Dict[str, Any]:
        fields = self.build_fields_from_defs(field_defs)
        return self.generate_model(class_name=class_name, fields=fields)

    def update_manifest(self, entries: List[Dict[str, Any]]) -> None:
        update_manifest(self.manifest_path, self.out_dir, entries)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Objective-C model parse classes and maintain JSON registry"
    )
    parser.add_argument("--class", dest="class_name", default="", help="Objective-C class name")
    parser.add_argument("--out", default="Model", help="Output directory")
    parser.add_argument("--fields", default="", help='Fields: "name:string,age:int,isVip:bool"')
    parser.add_argument("--json", default="", help="JSON file path (top-level object) to infer fields")
    parser.add_argument("--manifest", default="", help="Registry JSON path, default: <out>/model_registry.json")

    parser.add_argument("--random-count", type=int, default=0, help="Random model count")
    parser.add_argument("--word-file", default="word5w.txt", help="Word pool file for random generation")
    parser.add_argument("--class-prefix", default="", help="Class prefix for random models")
    parser.add_argument("--min-fields", type=int, default=4, help="Min fields per random model")
    parser.add_argument("--max-fields", type=int, default=8, help="Max fields per random model")
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    manifest_path = args.manifest or os.path.join(args.out, "model_registry.json")
    generator = OCModelGenerator(out_dir=args.out, manifest_path=manifest_path)
    entries: List[Dict[str, Any]] = []

    if args.class_name:
        if not args.fields and not args.json:
            raise ValueError("For --class mode, provide --fields or --json")
        fields: List[Tuple[str, str]] = []
        if args.fields:
            fields.extend(parse_fields_from_string(args.fields))
        if args.json:
            fields.extend(parse_fields_from_json(args.json))
        entries.append(generator.generate_model(args.class_name, fields))

    if args.random_count > 0:
        word_pool = load_words(args.word_file)
        if not word_pool:
            word_pool = DEFAULT_FIELD_POOL[:]
        for _ in range(args.random_count):
            class_word = random.choice(word_pool)
            class_name = to_class_name(class_word, args.class_prefix)
            fields = random_fields(word_pool, args.min_fields, args.max_fields)
            entries.append(generator.generate_model(class_name, fields))

    if not entries:
        raise ValueError("Nothing to generate. Use --class or --random-count")

    generator.update_manifest(entries)


if __name__ == "__main__":
    main()

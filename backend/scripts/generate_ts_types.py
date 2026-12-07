"""Generate TypeScript API types directly from FastAPI OpenAPI schemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.main import app


def _schema_to_ts(schema: dict[str, Any], defs: dict[str, Any]) -> str:
    if "$ref" in schema:
        ref_name = schema["$ref"].split("/")[-1]
        return ref_name
    if "anyOf" in schema:
        parts = [_schema_to_ts(sub, defs) for sub in schema["anyOf"]]
        return " | ".join(dict.fromkeys(parts))
    if "enum" in schema:
        return " | ".join(json.dumps(v) for v in schema["enum"])
    if "const" in schema:
        return json.dumps(schema["const"])
    t = schema.get("type")
    if t == "string":
        return "string"
    if t in ("integer", "number"):
        return "number"
    if t == "boolean":
        return "boolean"
    if t == "null":
        return "null"
    if t == "array":
        item_ts = _schema_to_ts(schema.get("items", {}), defs)
        return f"Array<{item_ts}>"
    if t == "object":
        addl = schema.get("additionalProperties")
        if isinstance(addl, dict):
            return f"Record<string, {_schema_to_ts(addl, defs)}>"
        return "Record<string, unknown>"
    return "unknown"


def generate_ts_types(out_path: Path) -> Path:
    schema = app.openapi()
    defs = schema.get("components", {}).get("schemas", {})

    lines = [
        "/* Auto-generated from FastAPI OpenAPI schema (backend/scripts/generate_ts_types.py). Do not edit manually. */",
        "",
    ]
    for name, model_schema in defs.items():
        props = model_schema.get("properties", {})
        required = set(model_schema.get("required", []))
        lines.append(f"export interface {name} {{")
        for prop_name, prop_schema in props.items():
            opt = "" if prop_name in required else "?"
            ts_type = _schema_to_ts(prop_schema, defs)
            lines.append(f"  {prop_name}{opt}: {ts_type};")
        lines.append("}")
        lines.append("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


if __name__ == "__main__":
    dest = Path("frontend/src/types/api.generated.ts")
    generate_ts_types(dest)
    print(f"Generated TypeScript types at {dest}")

"""Compare two versions of the API contract and list the changes that break clients.

    python tools/contract_diff.py viejo.json nuevo.json

Solo usa la biblioteca estándar de Python 3.10+; funciona con cualquier OpenAPI 3,
lo genere el framework que sea.

Exit code 1 if something breaks, 2 if a contract cannot be read.
Compatible changes (a new route, a new
optional field, a new response field) are not reported.

What counts as breaking:
- a route or a method that disappears;
- a new required parameter, or a new required field in a request body;
- a field that disappears from a successful response, or that stops being
  always present (required) there;
- a field, parameter or body whose type changes.
"""

import json
import sys

METHODS = ("get", "post", "put", "patch", "delete")


class Spec:
    def __init__(self, data: dict):
        self.data = data
        self.schemas = data.get("components", {}).get("schemas", {})

    def resolve(self, schema: dict | None, seen: frozenset = frozenset()) -> tuple[dict, frozenset]:
        """Follows $ref (and a lone allOf wrapper) to the real schema."""
        schema = schema or {}
        while True:
            if "$ref" in schema:
                name = schema["$ref"].rsplit("/", 1)[-1]
                if name in seen:
                    return {}, seen
                seen = seen | {name}
                schema = self.schemas.get(name, {})
            elif list(schema) == ["allOf"] and len(schema["allOf"]) == 1:
                schema = schema["allOf"][0]
            else:
                return schema, seen


def _type(schema: dict) -> str | None:
    """A comparable type label; None when the schema does not pin one."""
    if "type" in schema:
        return str(schema["type"])
    for key in ("anyOf", "oneOf"):
        if key in schema:
            types = sorted({str(s.get("type", s.get("$ref", "?"))) for s in schema[key] if s.get("type") != "null"})
            return f"{key}[{','.join(types)}]"
    return None


def _nullable(schema: dict) -> bool:
    return any(s.get("type") == "null" for s in schema.get("anyOf", []) + schema.get("oneOf", []))


def _unwrap_optional(schema: dict) -> dict:
    """`X | None` → X, so only the real type is compared."""
    for key in ("anyOf", "oneOf"):
        options = [s for s in schema.get(key, []) if s.get("type") != "null"]
        if key in schema and len(options) == 1:
            return options[0]
    return schema


def compare_schema(old_spec: Spec, new_spec: Spec, old: dict, new: dict, where: str, direction: str, out: list, seen=frozenset()):
    """direction: "request" (the client sends it) or "response" (the client reads it)."""
    old, seen_old = old_spec.resolve(old, seen)
    new, _ = new_spec.resolve(new, seen)
    if not old or not new:
        return
    seen = seen_old
    if direction == "response" and _nullable(new) and not _nullable(old):
        out.append(f"{where}: ahora puede venir null")
    old_u, new_u = _unwrap_optional(old), _unwrap_optional(new)
    old_u, _ = old_spec.resolve(old_u, seen)
    new_u, _ = new_spec.resolve(new_u, seen)
    t_old, t_new = _type(old_u), _type(new_u)
    if t_old and t_new and t_old != t_new:
        out.append(f"{where}: cambió de tipo ({t_old} → {t_new})")
        return

    if direction == "request" and "enum" in old_u and "enum" in new_u:
        removed = set(old_u["enum"]) - set(new_u["enum"])
        if removed:
            out.append(f"{where}: ya no acepta {sorted(removed, key=str)}")
    if direction == "response" and "enum" in old_u and "enum" in new_u:
        added = set(new_u["enum"]) - set(old_u["enum"])
        if added:
            out.append(f"{where}: puede traer valores nuevos {sorted(added, key=str)}")

    old_props, new_props = old_u.get("properties", {}), new_u.get("properties", {})
    old_req, new_req = set(old_u.get("required", [])), set(new_u.get("required", []))
    if direction == "request":
        for name in sorted(new_req - old_req):
            out.append(f"{where}.{name}: campo obligatorio nuevo")
    else:
        for name in sorted(set(old_props) - set(new_props)):
            out.append(f"{where}.{name}: ya no viene en la respuesta")
        for name in sorted((old_req & set(new_props)) - new_req):
            out.append(f"{where}.{name}: dejó de venir siempre")
    for name in sorted(set(old_props) & set(new_props)):
        compare_schema(old_spec, new_spec, old_props[name], new_props[name], f"{where}.{name}", direction, out, seen)

    if "items" in old_u and "items" in new_u:
        compare_schema(old_spec, new_spec, old_u["items"], new_u["items"], f"{where}[]", direction, out, seen)


def _params(operation: dict) -> dict[tuple[str, str], dict]:
    return {(p["in"], p["name"]): p for p in operation.get("parameters", [])}


def _json_body(operation: dict) -> dict | None:
    content = operation.get("requestBody", {}).get("content", {})
    return (content.get("application/json") or {}).get("schema")


def _ok_response(operation: dict) -> dict | None:
    for code, response in sorted(operation.get("responses", {}).items()):
        if code.startswith("2"):
            return (response.get("content", {}).get("application/json") or {}).get("schema")
    return None


def breaking_changes(old_data: dict, new_data: dict) -> list[str]:
    old_spec, new_spec = Spec(old_data), Spec(new_data)
    out: list[str] = []
    for path, old_item in sorted(old_data.get("paths", {}).items()):
        new_item = new_data.get("paths", {}).get(path)
        for method in METHODS:
            if method not in old_item:
                continue
            op = f"{method.upper()} {path}"
            if not new_item or method not in new_item:
                out.append(f"{op}: la ruta ya no existe")
                continue
            old_op, new_op = old_item[method], new_item[method]

            old_params, new_params = _params(old_op), _params(new_op)
            for key, param in sorted(new_params.items()):
                if param.get("required") and not (old_params.get(key) or {}).get("required"):
                    out.append(f"{op}: parámetro obligatorio nuevo «{key[1]}» ({key[0]})")
            for key in sorted(set(old_params) & set(new_params)):
                compare_schema(
                    old_spec, new_spec, old_params[key].get("schema", {}), new_params[key].get("schema", {}),
                    f"{op} parámetro «{key[1]}»", "request", out,
                )

            old_body, new_body = _json_body(old_op), _json_body(new_op)
            if new_body and not old_body and new_op.get("requestBody", {}).get("required"):
                out.append(f"{op}: ahora pide un cuerpo")
            elif old_body and new_body:
                compare_schema(old_spec, new_spec, old_body, new_body, f"{op} cuerpo", "request", out)

            old_resp, new_resp = _ok_response(old_op), _ok_response(new_op)
            if old_resp and new_resp:
                compare_schema(old_spec, new_spec, old_resp, new_resp, f"{op} respuesta", "response", out)
    return out


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    contracts = []
    for path in argv:
        try:
            with open(path, encoding="utf-8") as handle:
                contracts.append(json.load(handle))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"No se pudo leer el contrato {path}: {exc}", file=sys.stderr)
            return 2
    old, new = contracts
    changes = breaking_changes(old, new)
    if not changes:
        print("Sin cambios que rompan el contrato.")
        return 0
    print(f"{len(changes)} cambio(s) que pueden romper a los clientes:")
    for change in changes:
        print(f"  - {change}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


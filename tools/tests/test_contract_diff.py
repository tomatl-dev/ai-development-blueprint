"""Tests del comparador de contratos (sin dependencias).

    python3 -m unittest discover -s tools/tests     # o: pytest tools/tests
"""

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from contract_diff import breaking_changes  # noqa: E402


BASE = {
    "paths": {
        "/orders": {
            "get": {
                "parameters": [{"in": "query", "name": "page", "required": False, "schema": {"type": "integer"}}],
                "responses": {"200": {"content": {"application/json": {"schema": {"type": "array", "items": {"$ref": "#/components/schemas/Order"}}}}}},
            },
            "post": {
                "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": "#/components/schemas/OrderIn"}}}},
                "responses": {"201": {"content": {"application/json": {"schema": {"$ref": "#/components/schemas/Order"}}}}},
            },
        }
    },
    "components": {
        "schemas": {
            "Order": {
                "type": "object",
                "required": ["id", "status"],
                "properties": {
                    "id": {"type": "integer"},
                    "status": {"type": "string", "enum": ["nuevo", "vendido"]},
                    "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                },
            },
            "OrderIn": {
                "type": "object",
                "required": ["brand_id"],
                "properties": {"brand_id": {"type": "integer"}, "note": {"type": "string"}},
            },
        }
    },
}


def changed(mutate):
    new = copy.deepcopy(BASE)
    mutate(new)
    return breaking_changes(BASE, new)


def test_identical_contract_has_no_breaking_changes():
    assert breaking_changes(BASE, copy.deepcopy(BASE)) == []


def test_compatible_changes_are_not_reported():
    def mutate(d):
        d["paths"]["/products"] = {"get": {"responses": {}}}  # new route
        d["components"]["schemas"]["Order"]["properties"]["total"] = {"type": "number"}  # new response field
        d["components"]["schemas"]["OrderIn"]["properties"]["coupon"] = {"type": "string"}  # new optional input
        d["paths"]["/orders"]["get"]["parameters"].append({"in": "query", "name": "q", "required": False, "schema": {"type": "string"}})

    assert changed(mutate) == []


def test_removed_route_and_method():
    assert changed(lambda d: d["paths"]["/orders"].pop("post")) == ["POST /orders: la ruta ya no existe"]
    assert changed(lambda d: d["paths"].pop("/orders")) == ["GET /orders: la ruta ya no existe", "POST /orders: la ruta ya no existe"]


def test_response_shape_change_like_the_orders_pagination():
    def mutate(d):
        d["paths"]["/orders"]["get"]["responses"]["200"]["content"]["application/json"]["schema"] = {
            "type": "object",
            "properties": {"items": {"type": "array"}},
        }

    assert changed(mutate) == ["GET /orders respuesta: cambió de tipo (array → object)"]


def test_response_field_removed_or_no_longer_required():
    def removed(d):
        d["components"]["schemas"]["Order"]["properties"].pop("status")
        d["components"]["schemas"]["Order"]["required"] = ["id"]

    assert "GET /orders respuesta[].status: ya no viene en la respuesta" in changed(removed)
    assert changed(lambda d: d["components"]["schemas"]["Order"].update(required=["id"])) == [
        "GET /orders respuesta[].status: dejó de venir siempre",
        "POST /orders respuesta.status: dejó de venir siempre",
    ]


def test_new_required_input_and_parameter():
    def mutate(d):
        d["components"]["schemas"]["OrderIn"]["required"].append("note")
        d["paths"]["/orders"]["get"]["parameters"][0]["required"] = True

    assert changed(mutate) == [
        "GET /orders: parámetro obligatorio nuevo «page» (query)",
        "POST /orders cuerpo.note: campo obligatorio nuevo",
    ]


def test_type_and_enum_changes():
    def mutate(d):
        d["components"]["schemas"]["Order"]["properties"]["id"] = {"type": "string"}
        d["components"]["schemas"]["Order"]["properties"]["status"]["enum"].append("vencido")

    result = changed(mutate)
    assert "GET /orders respuesta[].id: cambió de tipo (integer → string)" in result
    assert "GET /orders respuesta[].status: puede traer valores nuevos ['vencido']" in result


def test_optional_wrapper_does_not_hide_or_fake_a_change():
    # `str | None` → `str | None`: nothing; `str` → `int | None` in a response: type change.
    assert changed(lambda d: None) == []

    def mutate(d):
        d["components"]["schemas"]["Order"]["properties"]["note"] = {"anyOf": [{"type": "integer"}, {"type": "null"}]}

    assert changed(mutate) == [
        "GET /orders respuesta[].note: cambió de tipo (string → integer)",
        "POST /orders respuesta.note: cambió de tipo (string → integer)",
    ]


def test_unreadable_contract_exits_2_without_traceback():
    import contextlib, io, tempfile
    from contract_diff import main
    with tempfile.TemporaryDirectory() as tmp:
        good, bad = Path(tmp) / "good.json", Path(tmp) / "bad.json"
        good.write_text("{}")
        bad.write_text("{no es json")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            for new in (bad, Path(tmp) / "missing.json"):
                try:
                    code = main([str(good), str(new)])
                except Exception as exc:  # el defecto: hoy sale con traceback
                    raise AssertionError(f"main lanzó {exc!r} en lugar de terminar con 2") from None
                assert code == 2, code
        messages = [l for l in err.getvalue().splitlines() if l.startswith("No se pudo leer")]
        # Solo los mensajes propios: un ResourceWarning también nombraba el archivo y daba un verde falso.
        assert len(messages) == 2, messages
        assert "bad.json" in messages[0] and "missing.json" in messages[1], messages


class ContractDiff(unittest.TestCase):
    """Corre las funciones test_* de arriba con unittest, sin pytest."""


for _name, _fn in list(globals().items()):
    if _name.startswith("test_") and callable(_fn):
        setattr(ContractDiff, _name, lambda self, fn=_fn: fn())
del _name, _fn

if __name__ == "__main__":
    unittest.main()

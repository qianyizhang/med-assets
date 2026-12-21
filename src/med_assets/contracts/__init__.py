"""Runtime validation for the generated Workbench contract subset."""

import math
import re

from .generated import SCHEMAS


class ContractError(ValueError):
    """A JSON value does not satisfy the named contract."""


def _same_json(left, right):
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_same_json(a, b) for a, b in zip(left, right, strict=True))
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_same_json(left[key], right[key]) for key in left)
    numbers = (int, float)
    comparable = type(left) is type(right) or (type(left) in numbers and type(right) in numbers)
    return comparable and left == right


def _matches(schema, value):
    try:
        _validate(schema, value, "$")
        return True
    except ContractError:
        return False


def _validate(schema, value, location):
    def expect(condition, message):
        if not condition:
            raise ContractError(f"{location}: {message}")

    if "$ref" in schema:
        _validate(SCHEMAS[schema["$ref"].split("/")[-1]], value, location)
    if "const" in schema:
        expect(_same_json(value, schema["const"]), "unexpected value")
    if "enum" in schema:
        expect(any(_same_json(value, item) for item in schema["enum"]), "unexpected value")
    if "anyOf" in schema:
        expect(any(_matches(choice, value) for choice in schema["anyOf"]), "no matching variant")
    if "oneOf" in schema:
        expect(sum(_matches(choice, value) for choice in schema["oneOf"]) == 1, "expected a single matching variant")
    if value is None and schema.get("type") == "null":
        return
    kind = schema.get("type")
    kinds = {"boolean": bool, "integer": int, "string": str, "array": list, "object": dict, "null": type(None)}
    if kind == "integer":
        expect(type(value) is int or (type(value) is float and value.is_integer()), "expected integer")
        expect(value >= schema.get("minimum", value), "integer below minimum")
    elif kind == "number":
        expect(type(value) in (int, float) and math.isfinite(value), "expected finite number")
    elif kind:
        expect(type(value) is kinds[kind], f"expected {kind}")

    if isinstance(value, dict):
        props = schema.get("properties", {})
        expect(set(schema.get("required", ())) <= value.keys(), "required field missing")
        extra = schema.get("additionalProperties", True)
        for name, item in value.items():
            rule = props.get(name, extra)
            expect(rule is not False, f"unexpected field {name!r}")
            if isinstance(rule, dict):
                _validate(rule, item, f"{location}.{name}")
    if isinstance(value, list):
        expect(schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", len(value)), "wrong array length")
        if schema.get("uniqueItems"):
            expect(all(not any(_same_json(item, earlier) for earlier in value[:index]) for index, item in enumerate(value)), "duplicate array item")
        if "items" in schema:
            for index, item in enumerate(value):
                _validate(schema["items"], item, f"{location}[{index}]")
    if isinstance(value, str):
        expect(schema.get("minLength", 0) <= len(value) <= schema.get("maxLength", len(value)), "wrong string length")
        if "pattern" in schema:
            expect(re.search(schema["pattern"], value, flags=re.ASCII) is not None, "wrong string format")


def validate(name: str, value: object) -> None:
    """Raise ContractError on the first structural error. Ownership checks follow at the caller."""
    _validate(SCHEMAS[name], value, name)

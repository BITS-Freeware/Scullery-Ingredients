"""A small JSON Schema validator, enough for the schemas in schemas/.

It knows these keywords and refuses a schema that uses any other, so a
schema can never ask for something this validator silently skips:
type, enum, const, properties, required, additionalProperties,
propertyNames, items, minItems, maxItems, uniqueItems, minLength, pattern,
minimum, $ref (to "#/$defs/<name>" only), and $defs. The keywords $schema,
$id, title, and description are read and ignored.

Python 3 standard library only.
"""

import re

KNOWN = {
    "type", "enum", "const", "properties", "required", "additionalProperties",
    "propertyNames", "items", "minItems", "maxItems", "uniqueItems", "minLength",
    "pattern", "minimum", "$ref", "$defs", "$schema", "$id", "title", "description",
}
TYPES = {
    "object": dict, "array": list, "string": str, "boolean": bool,
    "integer": int, "null": type(None),
}


def unknown_keywords(schema, path="#"):
    """Every keyword in the schema that this validator doesn't know."""
    found = []
    if isinstance(schema, dict):
        for key, value in schema.items():
            if key not in KNOWN:
                found.append(f"{path}/{key}")
            if key in ("properties", "$defs") and isinstance(value, dict):
                for name, inner in value.items():
                    found += unknown_keywords(inner, f"{path}/{key}/{name}")
            elif key in ("items", "additionalProperties", "propertyNames"):
                found += unknown_keywords(value, f"{path}/{key}")
    return found


def is_type(value, name):
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, TYPES[name])


def matches(pattern, value):
    """As JSON Schema's `pattern`, except that `$` means the very end: a
    trailing newline never slips through."""
    if pattern.endswith("$") and not pattern.endswith("\\$"):
        pattern = pattern[:-1] + "\\Z"
    return re.search(pattern, value) is not None


def validate(value, schema, root=None, path=""):
    """A list of (path, message) for everything in `value` that breaks the
    schema; empty when it fits."""
    root = schema if root is None else root
    if schema is True:
        return []
    if schema is False:
        return [(path, "is not allowed here")]
    if "$ref" in schema:
        name = schema["$ref"].rsplit("/", 1)[-1]
        return validate(value, root["$defs"][name], root, path)
    problems = []
    if "type" in schema and not is_type(value, schema["type"]):
        return [(path, f"must be {schema['type']}")]
    if "const" in schema and value != schema["const"]:
        problems.append((path, f"must be {schema['const']!r}"))
    if "enum" in schema and value not in schema["enum"]:
        problems.append((path, f"{value!r} is not one of {schema['enum']}"))
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            problems.append((path, "is too short"))
        if "pattern" in schema and not matches(schema["pattern"], value):
            problems.append((path, f"{value!r} doesn't fit {schema['pattern']}"))
    if is_type(value, "integer") and "minimum" in schema and value < schema["minimum"]:
        problems.append((path, f"must be at least {schema['minimum']}"))
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            problems.append((path, f"needs at least {schema['minItems']} items"))
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            problems.append((path, f"has more than {schema['maxItems']} items"))
        if schema.get("uniqueItems"):
            seen = []
            for item in value:
                if item in seen:
                    problems.append((path, f"lists {item!r} twice"))
                seen.append(item)
        if "items" in schema:
            for index, item in enumerate(value):
                problems += validate(item, schema["items"], root, f"{path}/{index}")
    if isinstance(value, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                problems.append((path, f"has no {name!r}"))
        for name, item in value.items():
            if "propertyNames" in schema:
                problems += validate(name, schema["propertyNames"], root, f"{path}/{name}")
            if name in properties:
                problems += validate(item, properties[name], root, f"{path}/{name}")
            elif "additionalProperties" in schema:
                extra = schema["additionalProperties"]
                if extra is False:
                    problems.append((path, f"has a field this file doesn't allow: {name!r}"))
                else:
                    problems += validate(item, extra, root, f"{path}/{name}")
    return problems

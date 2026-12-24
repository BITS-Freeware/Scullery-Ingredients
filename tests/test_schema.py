"""The small JSON Schema validator, and the schemas themselves."""

import os
import unittest

import helpers
import schema


class ValidatorTests(unittest.TestCase):
    def problems(self, value, rule):
        return [message for _, message in schema.validate(value, rule)]

    def test_types_and_required_fields(self):
        rule = {"type": "object", "required": ["id"], "properties": {"id": {"type": "string"}}}
        self.assertEqual(self.problems({"id": "a"}, rule), [])
        self.assertEqual(len(self.problems({}, rule)), 1)
        self.assertEqual(len(self.problems({"id": 1}, rule)), 1)
        self.assertEqual(len(self.problems([], rule)), 1)

    def test_true_is_not_an_integer(self):
        self.assertEqual(len(self.problems(True, {"type": "integer"})), 1)
        self.assertEqual(self.problems(3, {"type": "integer", "minimum": 1}), [])
        self.assertEqual(len(self.problems(0, {"type": "integer", "minimum": 1})), 1)

    def test_fields_the_schema_does_not_name(self):
        rule = {"type": "object", "additionalProperties": False, "properties": {"a": {}}}
        self.assertEqual(len(self.problems({"a": 1, "b": 2}, rule)), 1)
        open_rule = {"type": "object", "additionalProperties": {"type": "integer"}}
        self.assertEqual(len(self.problems({"b": "x"}, open_rule)), 1)

    def test_lists(self):
        rule = {"type": "array", "minItems": 1, "maxItems": 2, "uniqueItems": True,
                "items": {"enum": ["a", "b", "c"]}}
        self.assertEqual(self.problems(["a", "b"], rule), [])
        self.assertEqual(len(self.problems([], rule)), 1)
        self.assertEqual(len(self.problems(["a", "b", "c"], rule)), 1)
        self.assertEqual(len(self.problems(["a", "a"], rule)), 1)
        self.assertEqual(len(self.problems(["z"], rule)), 1)

    def test_strings_names_and_references(self):
        rule = {"type": "object", "propertyNames": {"enum": ["milk"]},
                "additionalProperties": {"$ref": "#/$defs/id"},
                "$defs": {"id": {"type": "string", "pattern": "^[a-z]+$", "minLength": 2}}}
        self.assertEqual(self.problems({"milk": "ab"}, rule), [])
        self.assertEqual(len(self.problems({"soy": "ab"}, rule)), 1)
        self.assertEqual(len(self.problems({"milk": "A"}, rule)), 2)

    def test_const(self):
        self.assertEqual(len(self.problems("active", {"const": "retired"})), 1)


class SchemaFileTests(unittest.TestCase):
    def test_every_schema_uses_only_keywords_the_validator_knows(self):
        folder = os.path.join(helpers.REPOSITORY, "schemas")
        names = sorted(os.listdir(folder))
        self.assertGreater(len(names), 5)
        for name in names:
            rule = helpers.catalogue.read_json(os.path.join(folder, name))
            self.assertEqual(schema.unknown_keywords(rule), [], name)

    def test_an_unknown_keyword_is_reported(self):
        self.assertEqual(schema.unknown_keywords({"properties": {"a": {"oneOf": []}}}),
                         ["#/properties/a/oneOf"])


if __name__ == "__main__":
    unittest.main()

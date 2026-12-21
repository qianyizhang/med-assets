"""Check the cross-language fixtures without requiring media bytes."""

import json
import unittest
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

from med_assets.contracts import SCHEMAS, ContractError, validate

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


class WorkbenchContractsTests(unittest.TestCase):
    def test_shared_fixtures(self):
        fixtures = read(ROOT / "packages/contracts/fixtures.json")
        outcomes = defaultdict(set)
        for index, fixture in enumerate(fixtures):
            outcomes[fixture["contract"]].add(fixture["valid"])
            with self.subTest(index=index, contract=fixture["contract"]):
                if fixture["valid"]:
                    validate(fixture["contract"], fixture["value"])
                else:
                    with self.assertRaises(ContractError):
                        validate(fixture["contract"], fixture["value"])
        self.assertEqual(outcomes, {name: {True, False} for name in SCHEMAS})

    def test_unique_items_uses_json_equality(self):
        with patch.dict(SCHEMAS, {"Unique": {"type": "array", "uniqueItems": True}}):
            validate("Unique", [True, 1, False, 0, {"items": [True]}, {"items": [1]}])
            for items in ([1, 1.0], [{"a": 1, "b": 2}, {"b": 2, "a": 1.0}]):
                with self.assertRaisesRegex(ContractError, "duplicate array item"):
                    validate("Unique", items)

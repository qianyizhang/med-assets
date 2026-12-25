"""Keep the serialized identities used by regional volume recipes stable."""

import hashlib
import unittest

from med_assets.ultrasound.ledger import digest, encode, read


class RegionalLedgerTest(unittest.TestCase):
    def test_structured_and_raw_identity(self):
        record = {"z": [True, "°"], "a": 1}
        expected = rb'{"a":1,"z":[true,"\u00b0"]}'
        self.assertEqual(encode(record), expected)
        self.assertEqual(read(expected), record)
        self.assertEqual(digest(record), hashlib.sha256(expected).hexdigest())
        self.assertEqual(digest(b"raw"), hashlib.sha256(b"raw").hexdigest())

    def test_ambiguous_records_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            read(b'{"id":"a","id":"b"}')
        with self.assertRaises(ValueError):
            encode({"value": float("nan")})

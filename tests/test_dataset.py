"""Validate the bundled evaluation dataset and retrieval configurations."""

import json
import unittest
from pathlib import Path

from graphrag.config import retrieval_profile

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class DatasetTests(unittest.TestCase):
    def test_reference_pairs(self):
        full = json.loads((EXAMPLES / "sample_queries.json").read_text(encoding="utf-8"))
        self.assertEqual(len(full), 66)
        self.assertEqual(len({entry["id"] for entry in full}), 66)
        reference = {item["query"]: item["output"] for item in full}
        for filename, count in (("sample_queries_mini.json", 5), ("sample_queries_micro.json", 1)):
            subset = json.loads((EXAMPLES / filename).read_text(encoding="utf-8"))
            self.assertEqual(len(subset), count)
            for item in subset:
                self.assertEqual(reference[item["query"]], item["output"])

    def test_retrieval_profiles(self):
        standard = retrieval_profile()
        broad = retrieval_profile("broad")
        self.assertEqual((standard.top_k_query, standard.max_word_matches), (3, 3))
        self.assertEqual((broad.top_k_query, broad.max_word_matches), (5, 5))
        self.assertEqual((standard.threshold_query, broad.threshold_query), (0.50, 0.40))
        self.assertEqual(standard.expansion_depth, 2)
        with self.assertRaises(ValueError):
            retrieval_profile("invalid")


if __name__ == "__main__":
    unittest.main()

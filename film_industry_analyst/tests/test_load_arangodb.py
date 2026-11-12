import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "film_arangodb_loader",
    Path(__file__).resolve().parents[1] / "src" / "load_arangodb.py",
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load src/load_arangodb.py")
_loader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(_loader)


class ArangoLoaderTests(unittest.TestCase):
    def test_entity_documents_keep_project_ids_and_aliases(self):
        entity = _loader.entity_document({
            "id": "person:example",
            "name": "Example Actor",
            "type": "PERSON",
            "aliases": "Example | E. Actor",
            "n_docs": "3",
            "degree": "4",
        })

        self.assertEqual(entity["source_id"], "person:example")
        self.assertEqual(entity["entity_type"], "PERSON")
        self.assertEqual(entity["aliases"], ["Example", "E. Actor"])
        self.assertEqual(entity["n_docs"], 3)
        self.assertEqual(len(entity["_key"]), 64)

    def test_relation_documents_preserve_graph_and_evidence_fields(self):
        source_key = _loader.stable_key("person:example")
        target_key = _loader.stable_key("film:example")
        relation = _loader.relation_document({
            "src": "person:example",
            "dst": "film:example",
            "rel": "STARRED_IN",
            "n_docs": "2",
            "first_date": "2026-01-01",
            "last_date": "2026-01-02",
            "attrs_json": "{\"role\": [\"Lead\"]}",
            "evidence_json": "[\"Example Actor stars in Example Film.\"]",
            "sources_json": "[\"https://example.test/article\"]",
        }, {
            "person:example": source_key,
            "film:example": target_key,
        })

        self.assertEqual(relation["_from"], f"entities/{source_key}")
        self.assertEqual(relation["_to"], f"entities/{target_key}")
        self.assertEqual(relation["relation_type"], "STARRED_IN")
        self.assertEqual(relation["attrs"], {"role": ["Lead"]})
        self.assertEqual(relation["evidence"], ["Example Actor stars in Example Film."])
        self.assertEqual(relation["sources"], ["https://example.test/article"])

    def test_rejects_missing_relation_endpoints(self):
        with self.assertRaisesRegex(ValueError, "endpoint is missing"):
            _loader.relation_document({
                "src": "person:missing",
                "dst": "film:example",
                "rel": "STARRED_IN",
                "n_docs": "1",
                "first_date": "",
                "last_date": "",
                "attrs_json": "{}",
                "evidence_json": "[]",
                "sources_json": "[]",
            }, {})


if __name__ == "__main__":
    unittest.main()

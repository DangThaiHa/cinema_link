import importlib.util
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "film_rule_extract", Path(__file__).resolve().parents[1] / "src" / "extract.py"
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load src/extract.py")
_03_extract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(_03_extract)


class RuleExtractionTests(unittest.TestCase):
    def test_extracts_grounded_relations_and_canonical_aliases(self):
        doc = {
            "text": (
                "Robert Downey Jr. stars in Avengers: Endgame. "
                "Avengers: Endgame was produced by Marvel Studios. "
                "Avengers: Endgame is part of the MCU."
            )
        }

        result = _03_extract.extract_document(doc)
        relations = result["relations"]

        self.assertEqual(
            [(r["relation"], r["head"], r["tail"]) for r in relations],
            [
                ("STARRED_IN", "Robert Downey Jr.", "Avengers: Endgame"),
                ("PRODUCED_BY", "Avengers: Endgame", "Marvel Studios"),
                ("PART_OF_FRANCHISE", "Avengers: Endgame", "Marvel Cinematic Universe"),
            ],
        )
        self.assertTrue(all(r["evidence"] in doc["text"] for r in relations))
        self.assertTrue(all(r["certainty"] == "confirmed" for r in relations))

    def test_extracts_person_and_film_roles(self):
        result = _03_extract.extract_document({
            "text": "Bong Joon Ho directed Parasite. Parasite was directed by Bong Joon Ho."
        })

        self.assertEqual(len(result["relations"]), 2)
        self.assertTrue(all(r["relation"] == "DIRECTED" for r in result["relations"]))
        self.assertTrue(all(r["head_type"] == "PERSON" or r["tail_type"] == "PERSON"
                            for r in result["relations"]))

    def test_extracts_person_joining_a_film_franchise(self):
        title = "Ryan Gosling officially joins the MCU as Ghost Rider"
        result = _03_extract.extract_document({"title": title, "text": ""})["relations"]

        self.assertEqual(len(result), 1)
        self.assertEqual(
            (result[0]["head"], result[0]["head_type"], result[0]["relation"],
             result[0]["tail"], result[0]["tail_type"]),
            ("Ryan Gosling", "PERSON", "JOINS_FRANCHISE",
             "Marvel Cinematic Universe", "FRANCHISE"),
        )
        self.assertEqual(result[0]["evidence"], title)

    def test_marks_hedged_relations_as_rumors(self):
        result = _03_extract.extract_document({
            "text": "Robert Downey Jr. stars in Avengers: Endgame, reportedly."
        })

        self.assertEqual(len(result["relations"]), 1)
        self.assertEqual(result["relations"][0]["certainty"], "rumor")

    def test_does_not_infer_relations_without_supported_patterns(self):
        result = _03_extract.extract_document({
            "text": "Robert Downey Jr. may join a new project next year."
        })

        self.assertEqual(result["relations"], [])

    def test_rejects_non_person_phrases_in_cast_context(self):
        result = _03_extract.extract_document({
            "text": (
                "who also starred in La Palma. "
                "It features undercover footage of primates being transported in "
                "\"coffin-like\" containers then kept in cages no bigger than a telephone booth. "
                "Other stars include Anne Hathaway, Tom Holland, Zendaya, Robert Pattinson, "
                "Samantha Morton, Lupita Nyong'o and Charlize Theron. "
                "La Palma stars Severance breakout Olafur Darri Olafsson, Thea Sofie Loch Naess "
                "and Emily In Paris Season 6 Trailer Traipses Down Memory Lane From France."
            )
        })

        extracted_people = {
            entity["name"] for entity in result["entities"] if entity["type"] == "PERSON"
        }
        self.assertNotIn("who also", extracted_people)
        self.assertNotIn(
            "transported in \"coffin-like\" containers then kept in cages no bigger than a telephone booth",
            extracted_people,
        )
        self.assertNotIn("include Anne Hathaway", extracted_people)
        self.assertNotIn("Emily In Paris Season 6 Trailer Traipses Down Memory Lane From France",
                         extracted_people)
        self.assertNotIn(
            ("Other", "FILM"),
            {(entity["name"], entity["type"]) for entity in result["entities"]},
        )
        headline = _03_extract.extract_document({
            "text": "JoBe Cerny, Actor, Director and Voice of the Pillsbury Doughboy, Dies at 78."
        })
        self.assertNotIn(
            "Voice of the Pillsbury Doughboy",
            {entity["name"] for entity in headline["entities"]},
        )

    def test_extracts_vietnamese_relations(self):
        result = _03_extract.extract_document({
            "text": "Bong Joon Ho đạo diễn Parasite."
        })

        self.assertEqual(len(result["relations"]), 1)
        self.assertEqual(result["relations"][0]["relation"], "DIRECTED")
        self.assertEqual(result["relations"][0]["head"], "Bong Joon Ho")
        self.assertEqual(result["relations"][0]["tail"], "Parasite")

    def test_supports_ten_plus_ontology_relation_types(self):
        examples = {
            "WROTE": "Christopher Nolan wrote Oppenheimer.",
            "SIGNED_WITH": "Tom Cruise signed a multi-year deal with Paramount Pictures.",
            "REPLACED_BY": "Chris Evans was replaced by Tom Holland in Avengers: Endgame.",
            "BOX_OFFICE_RIVAL": "Dune: Part Two will clash with Barbie at the box office.",
            "WON_AWARD": "Bong Joon Ho won an Oscar for Parasite.",
            "NOMINATED_FOR": "Robert Downey Jr. was nominated for an Oscar.",
            "OWNED_BY": "Marvel Studios was acquired by The Walt Disney Company.",
        }

        for expected_relation, text in examples.items():
            with self.subTest(relation=expected_relation):
                relations = _03_extract.extract_document({"text": text})["relations"]
                matched = [edge for edge in relations if edge["relation"] == expected_relation]
                self.assertEqual(len(matched), 1)
                self.assertIn(matched[0]["evidence"], text)

        replaced = _03_extract.extract_document({
            "text": examples["REPLACED_BY"]
        })["relations"][0]
        self.assertEqual(replaced["tail"], "Tom Holland")
        self.assertEqual(replaced["attrs"]["film"], "Avengers: Endgame")

    def test_extracts_cast_list_and_reverses_passive_relations(self):
        cast = _03_extract.extract_document({
            "text": (
                "Theo James, Hoyeon, Yeom Hye-ran and Christian Slater round out "
                "the movie's cast for The Hole theatrically on June 25."
            )
        })["relations"]
        self.assertEqual(
            {(edge["head"], edge["tail"]) for edge in cast if edge["relation"] == "STARRED_IN"},
            {
                ("Theo James", "The Hole"),
                ("Hoyeon", "The Hole"),
                ("Yeom Hye-ran", "The Hole"),
                ("Christian Slater", "The Hole"),
            },
        )

        relations = _03_extract.extract_document({
            "text": (
                "The Hole was directed by Kim Jee-woon. "
                "The Hole was produced by Marvel Studios. "
                "The Hole features Theo James."
            )
        })["relations"]
        self.assertEqual(
            {(edge["relation"], edge["head"], edge["tail"], edge["head_type"], edge["tail_type"])
             for edge in relations},
            {
                ("DIRECTED", "Kim Jee-woon", "The Hole", "PERSON", "FILM"),
                ("PRODUCED_BY", "The Hole", "Marvel Studios", "FILM", "STUDIO"),
                ("STARRED_IN", "Theo James", "The Hole", "PERSON", "FILM"),
            },
        )

    def test_uses_article_title_as_verbatim_evidence(self):
        title = "Robert Downey Jr. stars in Avengers: Endgame"
        result = _03_extract.extract_document({"title": title, "text": "A story about a film."})

        self.assertEqual(len(result["relations"]), 1)
        self.assertEqual(result["relations"][0]["evidence"], title)

    def test_extracts_cast_and_credits_from_appositive_sentences(self):
        relations = _03_extract.extract_document({
            "text": (
                "The Mosquito Bowl, directed by Peter Berg, stars Jesse Plemons and "
                "Michael B. Jordan. "
                "Oppenheimer, written and directed by Christopher Nolan."
            )
        })["relations"]
        triples = {(edge["relation"], edge["head"], edge["tail"]) for edge in relations}
        self.assertIn(("DIRECTED", "Peter Berg", "The Mosquito Bowl"), triples)
        self.assertIn(("STARRED_IN", "Jesse Plemons", "The Mosquito Bowl"), triples)
        self.assertIn(("STARRED_IN", "Michael B. Jordan", "The Mosquito Bowl"), triples)
        self.assertIn(("DIRECTED", "Christopher Nolan", "Oppenheimer"), triples)
        self.assertIn(("WROTE", "Christopher Nolan", "Oppenheimer"), triples)

    def test_extracts_award_nominations_with_earned_verb(self):
        result = _03_extract.extract_document({
            "text": "Julia Roberts earned her first Oscar nomination for Steel Magnolias."
        })["relations"]
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["relation"], "NOMINATED_FOR")
        self.assertEqual(result[0]["head"], "Julia Roberts")
        self.assertEqual(result[0]["tail"], "Academy Awards")

    def test_resolves_generic_film_references_from_quoted_headline_title(self):
        result = _03_extract.extract_document({
            "title": (
                "‘Guarding Stars’ Trailer: Leighton Meester, Jared Padalecki Star "
                "in Fake-Dating Holiday Romance"
            ),
            "text": (
                "The film is directed by Elizabeth Allen Rosenbaum and written by "
                "Erin Cardillo, Richard Keith, Gina Matthews and Grant Scharbo."
            ),
        })["relations"]
        triples = {(edge["relation"], edge["head"], edge["tail"]) for edge in result}
        self.assertIn(("DIRECTED", "Elizabeth Allen Rosenbaum", "Guarding Stars"), triples)
        self.assertIn(("WROTE", "Erin Cardillo", "Guarding Stars"), triples)
        self.assertIn(("WROTE", "Grant Scharbo", "Guarding Stars"), triples)
        self.assertTrue(all(edge["evidence"] in (
            "The film is directed by Elizabeth Allen Rosenbaum and written by "
            "Erin Cardillo, Richard Keith, Gina Matthews and Grant Scharbo.",
        ) for edge in result))

    def test_extracts_agency_signature_and_co_mention_relation(self):
        relations = _03_extract.extract_document({
            "text": (
                "Tom Cruise signed an overall deal with CAA. "
                "Tom Cruise and Emily Blunt star in Mission Impossible."
            )
        })["relations"]
        signed = [edge for edge in relations if edge["relation"] == "SIGNED_WITH"]
        co_mentioned = [edge for edge in relations if edge["relation"] == "CO_MENTIONED_WITH"]
        self.assertEqual(len(signed), 1)
        self.assertEqual(signed[0]["tail"], "Creative Artists Agency")
        self.assertEqual(signed[0]["tail_type"], "AGENCY")
        self.assertIn(
            ("Emily Blunt", "Tom Cruise", "Tom Cruise and Emily Blunt star in Mission Impossible."),
            {(edge["head"], edge["tail"], edge["evidence"]) for edge in co_mentioned},
        )
        self.assertIn(
            ("Emily Blunt", "Tom Cruise", "Mission Impossible"),
            {(edge["head"], edge["tail"], edge["attrs"]["film"])
             for edge in relations if edge["relation"] == "CO_STARRED_WITH"},
        )


if __name__ == "__main__":
    unittest.main()

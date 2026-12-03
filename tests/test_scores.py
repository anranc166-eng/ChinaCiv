import unittest

from pipeline.scores import ROOT, build, read_csv, read_json


class ScoreTests(unittest.TestCase):
    def test_rank_and_province_only_and_wonder_bonus(self):
        cities = [{"id": "110000", "states": ["11"]}, {"id": "120000", "states": ["12"]}]
        states = [{"fips": p} for p in ("11", "12", "13", "81")]
        schools = [
            {"id": "a", "province": "11", "city": "110000", "level": "985"},
            {"id": "b", "province": "12", "city": "", "level": "985"},
        ]
        scenic = [{"id": "a", "province": "11", "city": "110000", "level": "5A"}]
        wonders = [{"id": "a", "state": "11", "cbsa": "110000"}]
        d = build(cities, states, wonders, schools, scenic)
        self.assertEqual(d["nation"]["science"]["score"], 60)
        self.assertEqual(d["nation"]["science"]["provinceOnly"], 1)
        self.assertEqual([d["states"][p]["science"]["rank"] for p in ("11", "12", "13")], [1, 1, 3])
        self.assertEqual(d["cities"]["120000"]["science"]["score"], 0)
        self.assertEqual(d["cities"]["110000"]["culture"]["score"], 20)
        self.assertNotIn("81", d["states"])
        with self.assertRaises(ValueError):
            build(cities, states, wonders, schools * 2, scenic)
        with self.assertRaises(ValueError):
            build(cities, states, wonders, schools, [{**scenic[0], "city": "120000"}])

    def test_checked_snapshot_matches_rebuild(self):
        data = ROOT / "web/data"
        src = ROOT / "pipeline/score_data"
        doc = build(read_json(data / "cities.json"), read_json(data / "states.json"),
                    read_json(data / "wonders.json")["wonders"], read_csv(src / "schools.csv"),
                    read_csv(src / "scenic.csv"))
        self.assertEqual(doc, read_json(data / "scores.json"))
        self.assertEqual(len(doc["states"]), 31)
        self.assertEqual(doc["nation"]["science"]["counts"], {"本科": 1300, "211": 74, "985": 38})
        self.assertEqual(doc["nation"]["science"]["score"], 3180)
        self.assertEqual(doc["nation"]["culture"]["counts"]["5A"], 359)
        for k in ("science", "culture"):
            self.assertEqual(doc["nation"][k]["score"], sum(p[k]["score"] for p in doc["states"].values()))

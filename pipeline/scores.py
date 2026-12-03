"""Build attributed technology/culture scores from normalized public-source CSVs.

Run with python -m pipeline.scores. This isolated build does not alter economic data.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COUNTS = {"science": {"本科": 1, "211": 10, "985": 30},
          "culture": {"4A": 1, "5A": 10, "奇观": 10}}
MAINLAND = set("11 12 13 14 15 21 22 23 31 32 33 34 35 36 37 41 42 43 44 45 46 50 51 52 53 54 61 62 63 64 65".split())
SCIENCE_SOURCE = "教育部 2026-06-17 普通高校名录与历史 985／211 名单"
CULTURE_SOURCE = "Atlas of China 景区名录（CC BY 4.0）与本项目奇观"


def build(cities, states, wonders, schools, scenic):
    city_to_province = {c["id"]: c["states"][0] for c in cities if c["states"]}
    provinces = {s["fips"] for s in states if s["fips"] in MAINLAND}
    out_cities = {c: {} for c, p in city_to_province.items() if p in provinces}
    out_states = {p: {} for p in sorted(provinces)}
    national = {}

    def fill(key, records):
        weights = COUNTS[key]
        acc = {p: dict.fromkeys(weights, 0) for p in sorted(provinces)}
        city_acc = {c: dict.fromkeys(weights, 0) for c in out_cities}
        seen = set()
        for rid, prov, city, level in records:
            if not rid or rid in seen:
                raise ValueError(f"{key}: duplicate or empty id {rid}")
            seen.add(rid)
            if level not in weights or prov not in acc or (city and city_to_province.get(city) != prov):
                raise ValueError(f"{key}: invalid level or geography: {rid}, {prov}, {city}, {level}")
            acc[prov][level] += 1
            if city:
                city_acc[city][level] += 1

        def summary(counts):
            return {"score": sum(counts[k] * weights[k] for k in weights), "counts": counts}

        national[key] = summary({k: sum(c[k] for c in acc.values()) for k in weights})
        national[key]["provinceOnly"] = sum(sum(c.values()) for c in acc.values()) - sum(
            sum(c.values()) for c in city_acc.values())
        for group, result in ((acc, out_states), (city_acc, out_cities)):
            prev = None
            rank = 0
            for position, (code, counts) in enumerate(
                sorted(group.items(), key=lambda item: (-summary(item[1])["score"], item[0])), 1
            ):
                row = summary(counts)
                if row["score"] != prev:
                    rank = position
                    prev = row["score"]
                result[code][key] = {**row, "rank": rank}

    fill("science", ((r["id"], r["province"], r["city"], r["level"]) for r in schools))
    scenic_records = [("scenic:" + r["id"], r["province"], r["city"], r["level"]) for r in scenic]
    wonder_records = []
    for w in wonders:
        prov = w.get("state")
        if prov not in provinces:
            continue
        city = w.get("cbsa")
        if city_to_province.get(city) != prov:
            city = ""
        wonder_records.append(("wonder:" + w["id"], prov, city, "奇观"))
    fill("culture", scenic_records + wonder_records)
    return {
        "version": 1,
        "metrics": {
            "science": {
                "label": "科技", "source": SCIENCE_SOURCE,
                "description": "普通本科 1 分、211 本科 10 分、985 高校 30 分。同一院校只按最高档计一次；含职业本科，按教育部名录所在地归属。不统计名录之外的军校。",
                "weights": COUNTS["science"],
            },
            "culture": {
                "label": "文化", "source": CULTURE_SOURCE,
                "description": "4A 景区 1 分、5A 景区 10 分、地图奇观另加 10 分。同一景区不重复计 4A 和 5A。4A 是公开名录快照，未验证收录完整；文化排名仅代表这份快照。",
                "weights": COUNTS["culture"],
            },
        },
        "nation": national, "states": out_states, "cities": out_cities,
    }


def read_json(p):
    return json.loads(p.read_text(encoding="utf-8"))


def read_csv(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    web = ROOT / "web/data"
    source = ROOT / "pipeline/score_data"
    doc = build(read_json(web / "cities.json"), read_json(web / "states.json"),
                read_json(web / "wonders.json")["wonders"], read_csv(source / "schools.csv"),
                read_csv(source / "scenic.csv"))
    (web / "scores.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

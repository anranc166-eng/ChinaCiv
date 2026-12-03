"""Refresh normalized points input from already-downloaded public source files.

Only this import needs xlrd (for the historical .xls format); the score build is stdlib only.
Run with the source directory and Atlas city crosswalk documented in docs/SCORES.md.
"""
import csv
import gzip
import html
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

from .scores import MAINLAND, ROOT

MUNICIPALITIES = {"11", "12", "31", "50"}
SCHOOL_CITY = {("32", "昆山市"): "320500", ("13", "天津市"): "120000",
               ("54", "咸阳市"): "610400"}
SCHOOL_PROVINCE_ONLY = {"阿拉尔市", "石河子市", "图木舒克市", "铁门关市"}
HISTORICAL_SPLITS = {
    "中国矿业大学": ("中国矿业大学", "中国矿业大学（北京）"),
    "中国石油大学": ("中国石油大学（华东）", "中国石油大学（北京）"),
    "中国地质大学": ("中国地质大学（武汉）", "中国地质大学（北京）"),
}
OFF_ROSTER = {"国防科学技术大学", "第二军医大学", "第四军医大学"}
S5_CITY = {"34916": "", "34948": "371300", "35083": "530500", "35111": "632500",
           "34978": "", "35031": "", "35030": "", "35029": "", "35138": ""}


def key(s):
    return re.sub(r"[^\w]", "", unicodedata.normalize("NFKC", s)).casefold()


def read_csv(path):
    data = path.read_bytes()
    if data.startswith(b"\x1f\x8b"):
        data = gzip.decompress(data)
    return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))


def roster(path):
    raw = path.read_text(encoding="utf-8").split('id="downloadContent"', 1)[1]
    table = re.search(r"<table\b.*?</table>", raw, re.S | re.I)[0]
    return [re.sub(r"\s+", "", html.unescape(re.sub(r"<[^>]*>", "", x)))
            for x in re.findall(r"<td\b[^>]*>(.*?)</td>", table, re.S | re.I)]


def schools(d, cities, provinces):
    import xlrd

    eligible985 = set(map(key, roster(d / "985.html"))) - set(map(key, OFF_ROSTER))
    eligible211 = {key(n) for historic in roster(d / "211.html") if historic not in OFF_ROSTER
                   for n in HISTORICAL_SPLITS.get(historic, (historic,))}
    sheet = xlrd.open_workbook(d / "schools.xls").sheet_by_index(0)
    out = []
    matched = set()
    p = None
    for row_label, name, code, _, place, degree, _ in map(sheet.row_values, range(sheet.nrows)):
        header = re.fullmatch(r"(.+?)（\d+所）", str(row_label).strip())
        if header:
            p = provinces[header[1]]
        if degree != "本科":
            continue
        code = str(int(code))
        city = cities.get((p, key(place))) or SCHOOL_CITY.get((p, place))
        if not city and not (p == "65" and place in SCHOOL_PROVINCE_ONLY):
            raise ValueError(f"Unknown university location: {name} {p} {place}")
        province = city[:2] if city else p  # physical city takes precedence for cross-province cases
        n = key(name)
        matched.add(n)
        tier = "985" if n in eligible985 else "211" if n in eligible211 else "本科"
        out.append((code, name, province, city or "", tier))
    if len(out) != 1412 or eligible985 - matched or eligible211 - matched:
        raise ValueError(f"Roster reconciliation: {len(out)}, 985 missing {eligible985-matched}, 211 missing {eligible211-matched}")
    return sorted(out)


def scenic(d, crosswalk, cities):
    five = read_csv(d / "5a.csv")
    five_ids = {x["atlas_id"] for x in five if x["atlas_id"]}
    five_names = {(x["region_id"][:2], key(x["name_zh"])) for x in five}
    four = {}
    out = []
    for r in read_csv(d / "sites.csv"):
        p = r["region_id"][:2]
        name = r["name_zh"]
        ids = set(x.strip() for x in r["designations"].split(";"))
        if p not in MAINLAND or "4A" not in ids or "5A" in ids or r["id"] in five_ids or (p, key(name)) in five_names:
            continue
        slot = (p, r["city"])
        if not name or slot not in crosswalk:
            raise ValueError(f"Unmapped 4A record: {name}, {slot}")
        k = (p, key(name))
        val = (r["id"], name, p, crosswalk[slot], "4A")
        # The Atlas can have homonymous entities; preserve those in different prefectures.
        four.setdefault((k, val[3]), val)
    for r in five:
        p = r["region_id"][:2]
        if p not in MAINLAND:
            continue
        rid, n = r["mct_id"], r["prefecture"]
        city = S5_CITY.get(rid) if rid in S5_CITY else (
            p + "0000" if p in MUNICIPALITIES else cities.get((p, key(n))))
        if city is None:
            raise ValueError(f"Unmapped 5A record: {rid}, {p}, {n}")
        out.append(("mct-" + rid, r["name_zh"], p, city, "5A"))
    return sorted([*four.values(), *out])


def main():
    src = Path(sys.argv[1])
    out = ROOT / "pipeline/score_data"
    raw_cities = json.loads((ROOT / "web/data/cities.json").read_text(encoding="utf-8"))
    city_aliases = {(c["states"][0], key(n)): c["id"] for c in raw_cities
                    for n in (c["name"], c.get("full") or c["name"], c["name"] + "州")}
    crosswalk = {(r["province"], r["city"]): r["city_id"] for r in read_csv(Path(sys.argv[2]))}
    states = json.loads((ROOT / "web/data/states.json").read_text(encoding="utf-8"))
    provinces = {s["full"]: s["fips"] for s in states} | {"广西回族自治区": "45"}  # typo in the source heading
    out.mkdir(exist_ok=True)
    for name, rows in (
        ("schools", schools(src, city_aliases, provinces)),
        ("scenic", scenic(src, crosswalk, city_aliases)),
    ):
        with (out / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(("id", "name", "province", "city", "level"))
            w.writerows(rows)
        print(name, len(rows))


if __name__ == "__main__":
    main()

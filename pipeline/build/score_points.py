"""Rebuild scored yields after the map geography and wonders are available."""
from ..scores import ROOT, main

REQUIRES = ["cities.json", "states.json", "wonders.json"]
PRODUCES = ["scores.json"]
EXTRA_INPUTS = [ROOT / "pipeline/score_data" / name for name in ("schools.csv", "scenic.csv")]
EXTRA_INPUTS.append(ROOT / "pipeline/scores.py")


def build():
    main()

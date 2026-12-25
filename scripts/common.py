"""Shared loaders for the DED system chart data (standard library only)."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def read_csv(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_all():
    return {
        "concepts": read_csv("concepts.csv"),
        "papers": read_csv("papers.csv"),
        "relations": read_csv("relations.csv"),
        "observations": read_csv("observations.csv"),
        "vocab": json.loads((DATA / "vocab.json").read_text(encoding="utf-8")),
    }


def split_ids(cell):
    """'I-12;I-01' -> ['I-12', 'I-01']"""
    return [x.strip() for x in (cell or "").split(";") if x.strip()]

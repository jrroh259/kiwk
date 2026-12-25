"""Check the data files before building the chart.

Usage:  python scripts/validate.py
Exit code 1 when an error is found (missing IDs, unknown values, broken references).
Warnings do not fail the check; they are listed in reports/todo.md by build.py.
"""
import re
import sys
from collections import Counter

from common import load_all, split_ids

REQUIRED = {
    "concepts": ["concept_id", "name_ko", "role", "group"],
    "papers": ["paper_id", "authors", "year", "doi", "source_read"],
    "relations": ["rel_id", "paper_id", "inputs", "output", "evidence", "semantics", "locator"],
    "observations": ["obs_id", "rel_id", "quantity", "value", "value_kind", "locator"],
}
ENUM = {
    "concepts": {"role": "role", "group": "group", "how_obtained": "how_obtained"},
    "papers": {"source_read": "source_read", "corpus_role": "corpus_role"},
    "relations": {"process_scope": "process_scope", "direction": "direction", "evidence": "evidence",
                  "semantics": "semantics", "mechanism_level": "mechanism_level", "review_status": "review_status"},
    "observations": {"value_kind": "value_kind"},
}
ID_KEY = {"concepts": "concept_id", "papers": "paper_id", "relations": "rel_id", "observations": "obs_id"}
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")


def main():
    d = load_all()
    vocab = d["vocab"]
    errors, warnings = [], []

    for table, rows in [(k, d[k]) for k in REQUIRED]:
        ids = Counter(r[ID_KEY[table]] for r in rows)
        for i, n in ids.items():
            if n > 1:
                errors.append(f"{table}: ID '{i}' appears {n} times")
        for line, r in enumerate(rows, start=2):
            for col in REQUIRED[table]:
                if not (r.get(col) or "").strip():
                    errors.append(f"{table} line {line}: '{col}' is empty")
            for col, vk in ENUM.get(table, {}).items():
                v = (r.get(col) or "").strip()
                if v and v not in vocab[vk]:
                    errors.append(f"{table} line {line}: {col}='{v}' not in vocab.json[{vk}]")

    concepts = {c["concept_id"]: c for c in d["concepts"]}
    papers = {p["paper_id"]: p for p in d["papers"]}
    rels = {r["rel_id"]: r for r in d["relations"]}

    for p in d["papers"]:
        if not DOI_RE.match(p["doi"].strip()):
            errors.append(f"papers: {p['paper_id']} DOI looks malformed: {p['doi']}")

    for r in d["relations"]:
        rid = r["rel_id"]
        if r["paper_id"] not in papers:
            errors.append(f"relations: {rid} cites unknown paper '{r['paper_id']}'")
        ins = split_ids(r["inputs"])
        for c in ins + [r["output"]]:
            if c not in concepts:
                errors.append(f"relations: {rid} uses unknown concept '{c}'")
        if r["output"] in ins:
            errors.append(f"relations: {rid} output is also an input")
        if r["output"] in concepts and concepts[r["output"]]["role"] == "Input":
            errors.append(f"relations: {rid} output '{r['output']}' has role Input")
        if r.get("joint") not in ("true", "false"):
            errors.append(f"relations: {rid} joint must be true/false")
        if "확인" in r["locator"]:
            warnings.append(f"{rid}: locator needs checking ({r['locator']})")

    for o in d["observations"]:
        if o["rel_id"] not in rels:
            errors.append(f"observations: {o['obs_id']} refers to unknown relation '{o['rel_id']}'")

    for msg in errors:
        print("ERROR  ", msg)
    for msg in warnings:
        print("WARN   ", msg)
    print(f"\n{len(errors)} error(s), {len(warnings)} warning(s). "
          f"{len(d['concepts'])} concepts, {len(d['papers'])} papers, "
          f"{len(d['relations'])} relations, {len(d['observations'])} observations.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

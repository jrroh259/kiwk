"""Build the chart data and the reports from data/*.csv.

Usage:  python scripts/build.py
Writes:
  docs/data/graph.json   data for the interactive chart (docs/index.html)
  docs/chart_offline.html the same chart with the data inside; open it by double-click
  reports/coverage.md    which papers support which concept-to-concept relation
  reports/gaps.md        role combinations and concepts with no evidence
  reports/todo.md        what still has to be found or checked (papers, figures, locators)
"""
import json
from collections import defaultdict
from datetime import date

from common import ROOT, load_all, split_ids

DED_SCOPES = {"DED"}


def main():
    d = load_all()
    concepts = {c["concept_id"]: c for c in d["concepts"]}
    papers = {p["paper_id"]: p for p in d["papers"]}
    obs_by_rel = defaultdict(list)
    for o in d["observations"]:
        obs_by_rel[o["rel_id"]].append(o)

    # ---- edges: one per (input concept, relation)
    edges = []
    for r in d["relations"]:
        ins = split_ids(r["inputs"])
        for i in ins:
            edges.append({
                "id": f"{r['rel_id']}:{i}", "rel_id": r["rel_id"], "source": i, "target": r["output"],
                "paper": r["paper_id"], "scope": r["process_scope"], "semantics": r["semantics"],
                "evidence": r["evidence"], "joint": r["joint"] == "true" or len(ins) > 1,
                "direct_io": concepts[i]["role"] == "Input" and concepts[i]["group"] != "Testing" and concepts[r["output"]]["role"] == "Output",
            })

    graph = {
        "built": date.today().isoformat(),
        "concepts": d["concepts"],
        "papers": d["papers"],
        "relations": [dict(r, observations=obs_by_rel.get(r["rel_id"], [])) for r in d["relations"]],
        "edges": edges,
    }
    out = ROOT / "docs" / "data" / "graph.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(graph, ensure_ascii=False, indent=1), encoding="utf-8")

    # offline copy: the same page with the data inside, opens by double-click (no server needed)
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    hook = 'fetch("data/graph.json").then(r => r.json()).then(g => {'
    if hook in page:
        data = json.dumps(graph, ensure_ascii=False).replace("</", "<\\/")
        page = page.replace("<script>", "<script>const GRAPH = " + data + ";</script>\n<script>", 1)
        page = page.replace(hook, "Promise.resolve(GRAPH).then(g => {")
        (ROOT / "docs" / "chart_offline.html").write_text(page, encoding="utf-8")

    # ---- coverage: concept pair -> papers
    pair = defaultdict(lambda: defaultdict(set))
    for e in edges:
        pair[(e["source"], e["target"])][e["paper"]].add(e["semantics"])
    lines = ["# Coverage: 관계별 근거 문헌", "",
             "concept 쌍마다 근거 문헌과 관계 의미. 독립 문헌 수가 많을수록 반복 확인된 관계.", "",
             "| 입력 | 출력 | 문헌 수 | 문헌 (관계 의미) |", "|---|---|---|---|"]
    for (s, t), ps in sorted(pair.items(), key=lambda kv: -len(kv[1])):
        detail = "; ".join(f"{p} ({', '.join(sorted(v))})" for p, v in sorted(ps.items()))
        lines.append(f"| {s} {concepts[s]['name_ko']} | {t} {concepts[t]['name_ko']} | {len(ps)} | {detail} |")
    (ROOT / "reports" / "coverage.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # ---- gaps
    used = {e["source"] for e in edges} | {e["target"] for e in edges}
    unused = [c for c in d["concepts"] if c["concept_id"] not in used]
    ded = [e for e in edges if e["scope"] in DED_SCOPES]
    def role(cid):
        return concepts[cid]["role"]
    def grp(cid):
        return concepts[cid]["group"]
    micro_to_out_ded = [e for e in ded if role(e["target"]) == "Output" and grp(e["source"]) == "Microstructure"]
    micro_to_out_any = [e for e in edges if role(e["target"]) == "Output" and grp(e["source"]) == "Microstructure"]
    comp_to_micro_ded = [e for e in ded if grp(e["source"]) == "Composition" and grp(e["target"]) == "Microstructure"]
    comp_fixed_thermal = [r for r in d["relations"] if r["process_scope"] == "DED" and r["joint"] == "false"
                          and any(grp(i) == "Composition" for i in split_ids(r["inputs"]))
                          and grp(r["output"]) == "Microstructure"]
    direct = [e for e in edges if e["direct_io"]]
    g = ["# Gaps: 근거가 비어 있는 곳", "",
         f"- DED에서 미세조직 → 물성 관계: {len(micro_to_out_ded)}건 (모든 공정 포함 {len(micro_to_out_any)}건)",
         f"- DED에서 조성 → 미세조직 관계: {len(comp_to_micro_ded)}건, 그중 결합 비교가 아닌 것 {len(comp_fixed_thermal)}건 "
         f"({', '.join(r['rel_id'] for r in comp_fixed_thermal) or '없음'})",
         f"- Input → Output 직행 엣지 (중간 상태 미측정): {len(direct)}건 "
         f"({', '.join(sorted({e['rel_id'] for e in direct})) or '없음'})", "",
         "## 아직 관계가 없는 concept", ""]
    g += [f"- {c['concept_id']} {c['name_ko']} ({c['role']}, {c['group']})" for c in unused]
    (ROOT / "reports" / "gaps.md").write_text("\n".join(g) + "\n", encoding="utf-8")

    # ---- todo: what the user has to find or check
    cited = defaultdict(list)
    for r in d["relations"]:
        cited[r["paper_id"]].append(r["rel_id"])
    t = ["# To-do: 찾아야 할 자료와 확인할 항목", "",
         "build.py를 돌릴 때마다 다시 만들어짐. 위에서부터 처리.", "",
         "## 1. 원문 PDF가 필요한 논문", ""]
    label = {"web_summary": "웹 요약으로만 읽음", "secondary": "다른 논문 재수록으로만 확인", "metadata": "서지·키워드만 확인"}
    for pid, p in papers.items():
        if p["source_read"] != "pdf":
            rels = ", ".join(cited.get(pid, [])) or "관계 없음"
            t.append(f"- [ ] {p['authors']} {p['year']}, doi:{p['doi']} — {label[p['source_read']]}; 관련 기록: {rels}")
    t += ["", "## 2. 원문 위치를 다시 확인할 관계", ""]
    t += [f"- [ ] {r['rel_id']}: {r['locator']}" for r in d["relations"] if "확인" in r["locator"]]
    t += ["", "## 3. 그림에서 읽은 근사값 (표 값 또는 원본 데이터 요청 대상)", ""]
    t += [f"- [ ] {o['obs_id']} ({o['rel_id']}): {o['quantity']} = {o['value']} {o['unit']}, {o['locator']}"
          for o in d["observations"] if o["value_kind"] == "figure_read"]
    n_unres = sum(r["review_status"] == "unresolved" for r in d["relations"])
    t += ["", "## 4. 검토", "", f"- [ ] 검토 상태 unresolved: {n_unres} / {len(d['relations'])}건. "
          "원문과 대조한 뒤 approve / correct / reject로 바꾸기"]
    (ROOT / "reports" / "todo.md").write_text("\n".join(t) + "\n", encoding="utf-8")

    print(f"graph.json: {len(d['concepts'])} concepts, {len(edges)} edges from {len(d['relations'])} relations")
    print("reports: coverage.md, gaps.md, todo.md")


if __name__ == "__main__":
    main()

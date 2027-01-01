"""Merge fine-grained concepts into experiment-level blocks (approved 2027-01-02).

Run after the raw CSVs are written:  python scripts/consolidate.py
- data/concepts.csv         : merged blocks only
- data/relations.csv        : inputs/outputs renamed to the block ids
- data/relations_internal.csv, data/observations_internal.csv :
      records whose input and output fall in the same block after merging
      (kept for traceability, not drawn)
- data/concept_merge_map.csv: old id -> block id
A block keeps the id of one of its members so that earlier references still resolve.
"""
import csv, pathlib
D = pathlib.Path(__file__).resolve().parent.parent / "data"

# block id: (members, name_ko, name_en, group, unit, how_obtained, definition, record_note, principle, chart_view)
BLOCKS = {
 "I-01": (["I-01", "I-02", "I-05"], "입열 조건 (출력·속도)", "Heat input (power, speed)", "Processing", "W, mm/s, J/mm²", "set",
          "레이저 출력 P와 주사 속도 V. 에너지 밀도(P/V, P/(V·d) 등)는 이 둘에서 계산하는 파생 지표",
          "에너지 밀도만 보고한 기록은 정의식을 specimen 칸에 적음", "입열 → 용융풀 크기, G·R, dilution", "core"),
 "I-09": (["I-09", "I-12"], "공급 조성 (분말 조성·혼합비)", "Feedstock composition / blend", "Composition", "wt%", "set",
          "공급 분말의 명목 조성. FGM은 층별 A:B 혼합비로 바꾸는 경우", "명목 vs 실측, 혼합비 vs 실제 증착 조성", "희석 전 기준 조성", "core"),
 "I-10": (["I-10"], "모재 종류 (기판 조성)", "Substrate material", "Composition", "—", "set",
          "적층하는 기판(모재)의 합금 종류", "이종 적층이면 희석으로 섞이는 조성의 출처", "희석의 상대 조성", "core"),
 "I-07": (["I-07", "I-13"], "층간 열 관리 (휴지 시간·층간 온도)", "Interlayer thermal control", "Processing", "s, °C", "set",
          "층 사이 대기 시간(연속 vs 간헐 적층)과 다음 층 시작 시 온도, 기판 예열", "측정 위치, 휴지 중 냉각 온도", "열 축적 → G 감소, 용융선 아래 G/R", "core"),
 "I-16": (["I-16"], "측정 위치 (적층 높이·층)", "Measurement position (build height / layer)", "Testing", "mm", "set",
          "시편·측정점의 기판 기준 높이 또는 층 번호 (설계 변수가 아닌 측정 조건)", "기판 기준 거리", "높이에 따른 열 축적·희석 변화", "condition"),
 "S-01": (["S-01", "S-02", "S-03"], "용융풀 형상·경계 곡률", "Melt pool shape / boundary curvature", "Thermal", "μm, °", "measured",
          "깊이·폭·길이, 꼬리 형상, 경계 곡률과 법선 각 θ", "단면·표면 관찰, 2D 단면 한정", "R = V cos θ, 열류 방향 분포", "core"),
 "S-04": (["S-04", "S-05", "S-06"], "응고 계면 열 조건 (G, R, G·R, G/R)", "Solidification thermal condition (G, R)", "Thermal", "K/m, m/s, K/s", "computed",
          "온도구배 G, 성장 속도 R, 냉각 속도 G·R, 형태 인자 G/R", "측정값(열화상·열전대 냉각 속도)과 계산값(모사 G) 구분", "G/R → 응고 형태·CET, G·R → 조직 크기", "core"),
 "S-07": (["S-07", "S-08", "S-09"], "희석·국부 조성", "Dilution / local composition", "Composition", "%, wt%", "measured",
          "희석률 D, 위치별 실측 조성(EDS), 미혼합 영역", "조성 기준 vs 면적 기준 희석률, 분석 위치", "m, k, ΔT₀의 입력 조성", "core"),
 "M-03": (["M-01", "M-02", "M-03", "M-04", "M-05", "M-10"], "용질 인자 (m, k, ΔT₀, Q, 조성적 과냉)", "Solute factors", "Solidification", "—", "computed",
          "액상선 기울기, 분배계수, 응고 온도 구간, 성장 제한 인자, 조성적 과냉 지표, 수지상 끝 과냉", "CALPHAD·Scheil 등 계산 방식", "조성 → 응고 형태·CET", "faded"),
 "M-06": (["M-06"], "계면 에너지 이방성", "Interface energy anisotropy", "Solidification", "—", "computed",
          "고–액 계면 에너지의 방향 의존성 (ε₁, ε₂)", "조성 의존 데이터 적음", "우선 성장 방향 (<100> vs <110>)", "core"),
 "M-07": (["M-07"], "핵생성 자리 밀도", "Nucleation site density", "Solidification", "m⁻³", "computed",
          "등축정 핵생성 자리와 필요 과냉", "보정 변수로 쓰임", "CET", "faded"),
 "M-08": (["M-08"], "기판–증착층 결정 관계", "Substrate–deposit relation", "Solidification", "%", "computed",
          "결정 구조 동일 여부, 격자 불일치", "계면 상 생성 여부", "epitaxy 유지/단절", "core"),
 "M-09": (["M-09"], "어긋남 각 ψ", "Misorientation angle ψ", "Solidification", "°", "computed",
          "열류 방향과 <100> 사이 각", "2D 단면 한정", "경쟁 성장", "faded"),
 "S-11": (["S-10", "S-11", "S-24"], "응고 조직 (형태·수지상 간격)", "Solidification structure (morphology, λ1, λ2)", "Microstructure", "μm", "measured",
          "평면/셀/수지상 형태와 1차·2차 수지상 간격", "측정 단면·방향", "G/R, G·R 역산", "core"),
 "S-13": (["S-12", "S-13"], "결정립 형태·크기 (CET 포함)", "Grain morphology / size (incl. CET)", "Microstructure", "μm, %", "measured",
          "EBSD 결정립 크기·종횡비, 등축정 분율, stray grain", "경계각 기준(보통 15°), 등축 판정 기준", "경쟁 성장, CET", "core"),
 "S-16": (["S-14", "S-15", "S-16"], "Texture (성분·세기)", "Crystallographic texture", "Microstructure", "MUD", "measured",
          "<100>//BD 등 주요 성분, 극점도·IPF·ODF 최대 세기, 성장 방향 전환 위치", "지표 종류, 스텝, 결정립 수", "열류 방향과 쉬운 성장 방향의 선택 결과", "core"),
 "S-17": (["S-17", "S-18", "S-19"], "상·편석", "Phases / segregation", "Microstructure", "vol%", "measured",
          "Laves·탄화물·δ 페라이트 등 상 구성, 수지상 간 편석, 결정립계 상", "검출 한계, 분석 위치", "편석 → 균열, 강화", "core"),
}
KEEP = ["I-03", "I-04", "I-06", "I-08", "I-11", "I-14", "I-15", "I-17", "S-23", "S-21", "S-25", "S-26", "S-22",
        "O-01", "O-02", "O-03", "O-05", "O-06", "O-07", "O-08", "O-09", "O-11", "O-12", "O-13"]
FADED = {"I-08"}
ORDER = ["I-01", "I-03", "I-04", "I-06", "I-07", "I-08", "I-14", "I-17", "I-09", "I-10", "I-11", "I-15", "I-16",
         "S-01", "S-23", "S-04", "S-07", "M-03", "M-06", "M-07", "M-08", "M-09", "S-21",
         "S-11", "S-13", "S-16", "S-17", "S-25", "S-26", "S-22",
         "O-01", "O-06", "O-02", "O-08", "O-11", "O-09", "O-03", "O-07", "O-05", "O-12", "O-13"]

def rd(n): return list(csv.DictReader(open(D / n, encoding="utf-8")))
def wr(n, rows, fields):
    with open(D / n, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

C = {c["concept_id"]: c for c in rd("concepts.csv")}
if "I-02" not in C:
    raise SystemExit("concepts.csv is already consolidated; regenerate the raw CSVs first")
fields = list(next(iter(C.values())).keys())
M = {}
for b, v in BLOCKS.items():
    for m in v[0]: M[m] = b
for k in KEEP: M[k] = k
missing = set(C) - set(M)
assert not missing, missing
newC = {}
for b, v in BLOCKS.items():
    role = C[v[0][0]]["role"]
    newC[b] = dict(zip(fields, [b, v[1], v[2], role, v[3], v[4], v[5], v[6], v[7], v[8], v[9]]))
for k in KEEP:
    c = dict(C[k])
    c["chart_view"] = "faded" if k in FADED else "condition" if c["group"] == "Testing" else "core"
    newC[k] = c
assert set(newC) == set(ORDER), set(newC) ^ set(ORDER)
wr("concepts.csv", [newC[k] for k in ORDER], fields)
wr("concept_merge_map.csv", [{"old_id": o, "old_name_ko": C[o]["name_ko"], "block_id": M[o], "block_name_ko": newC[M[o]]["name_ko"]}
                             for o in sorted(C)], ["old_id", "old_name_ko", "block_id", "block_name_ko"])

R = rd("relations.csv"); rf = list(R[0].keys())
keep, internal = [], []
for r in R:
    out = M[r["output"]]
    ins = []
    for i in r["inputs"].split(";"):
        b = M[i]
        if b not in ins: ins.append(b)
    ext = [i for i in ins if i != out]
    r2 = dict(r); r2["output"] = out
    if not ext:
        r2["inputs"] = ";".join(ins); internal.append(r2)
    else:
        r2["inputs"] = ";".join(ext); keep.append(r2)
wr("relations.csv", keep, rf); wr("relations_internal.csv", internal, rf)
O = rd("observations.csv"); of = list(O[0].keys())
ik = {r["rel_id"] for r in internal}
wr("observations.csv", [o for o in O if o["rel_id"] not in ik], of)
wr("observations_internal.csv", [o for o in O if o["rel_id"] in ik], of)
print(f"concepts {len(C)} -> {len(newC)}; relations {len(R)} -> {len(keep)} (+{len(internal)} within-block kept aside)")

# keep the "추출 N건" count in papers.csv in step with the drawn records
import re, collections
P = rd("papers.csv"); pf = list(P[0].keys())
n = collections.Counter(r["paper_id"] for r in keep)
for p in P:
    p["status"] = re.sub(r"추출 \d+건", f"추출 {n[p['paper_id']]}건", p["status"])
wr("papers.csv", P, pf)

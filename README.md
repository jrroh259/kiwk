# DED 용융풀 응고 · 결정 선택 System Chart

DED(directed energy deposition)에서 **조성·공정 → 용융풀 열·응고 상태 → 조직·결함 → 물성**으로 이어지는 관계를 문헌 근거와 함께 기록하고, 그래프로 보는 저장소.

변수 역할과 기록 구조는 MatDREAMs(권민, 2026)의 정의를 따름.
- **역할:** Input / Intermediate / Output
- **노드 3층:** 표준 개념 → 문헌별 관계 기록 → 관측값
- **기록 필드:** 근거 유형, 결합 비교 여부, 원문 위치

LLM 자동 추출은 쓰지 않고, 사람이 원문을 읽고 CSV에 기록함.

## 차트 미리보기

DED 실험 문헌만 남긴 통합 차트 (선 굵기 = 지지 문헌 수):

![DED system chart](docs/images/system_chart_DED.png)

전체 (원리·계산 문헌 포함): [docs/images/system_chart.png](docs/images/system_chart.png)

이미지는 `docs/chart_offline.html`의 **PNG로 저장** 버튼으로 새로 만들어 `docs/images/`에 덮어 올리면 갱신됨.

## 구성

```
data/
  concepts.csv      표준 개념 (변수 사전): 역할, 그룹, 단위, 얻는 방법, 원리
  papers.csv        문헌 목록: DOI, 재료, 공정, 원문 확인 상태(source_read)
  relations.csv     관계 기록: 입력 → 출력, 시편, 비교 기준, 함께 바뀐 것, 근거 유형, 원문 위치
  observations.csv  관측값: 재사용할 숫자와 그 위치, 값의 성격(표/본문/그림 판독)
  vocab.json        허용 값 목록 (드롭다운 역할)
scripts/
  consolidate.py    세부 변수를 실험 단위 블록으로 합침 (원래 id → 블록 id는 data/concept_merge_map.csv)
  validate.py       ID 중복, 없는 참조, 허용되지 않은 값 검사
  build.py          docs/data/graph.json과 reports/*.md 생성
  bundle.py         검사 + 빌드 후 GitHub에 올릴 파일을 github_upload.zip으로 묶음
docs/
  index.html        인터랙티브 차트 (GitHub Pages로 공개)
reports/
  coverage.md       관계별 지지 문헌
  gaps.md           근거가 비어 있는 곳
  todo.md           찾아야 할 PDF, 다시 확인할 원문 위치, 그림 판독값
```

## 논문 한 편 추가하는 절차

1. **문헌 등록:** `papers.csv`에 한 줄 추가. `source_read`는 실제로 읽은 방식대로 적음.
   - `pdf`: 원문 PDF를 읽음
   - `web_summary`: 웹 요약만 읽음
   - `secondary`: 다른 논문에 재수록된 것만 봄
   - `metadata`: 서지 정보만 확인함
2. **개념 확인:** 필요한 개념이 `concepts.csv`에 없으면 추가. ID 규칙은 다음과 같음.
   - `I-`: Input
   - `S-`, `M-`: Intermediate
   - `O-`: Output
3. **관계 기록:** 논문이 보고한 **비교 하나당** `relations.csv`에 한 줄.
   - `inputs`: 입력이 여러 개면 `;`로 구분 (예: `I-12;I-01`)
   - `joint`: 다른 변수도 함께 바뀌었으면 `true`. 이 경우 `co_varied`에 무엇이 바뀌었는지 적음
   - `locator`: 표·그림·쪽 번호. 원문을 다시 찾을 수 있게 하는 핵심 필드
   - 중간 상태를 측정하지 않은 비교라도 중간 상태를 추정해 넣지 않음
4. **관측값 기록:** 재사용할 숫자는 `observations.csv`에 기록. 그래프에서 읽은 값은 `value_kind = figure_read`로 표시.
5. **검사와 빌드:**

```bash
python scripts/consolidate.py   # 원본 CSV를 새로 만든 직후 한 번만 (이미 합친 파일이면 멈춤)
python scripts/validate.py   # 오류가 0이어야 함
python scripts/build.py      # 차트 데이터와 보고서 갱신
python scripts/bundle.py     # 위 두 단계 + 업로드용 github_upload.zip 생성
```

6. **확인과 반영:** `reports/todo.md`를 확인한 뒤 commit, push.

CSV는 Excel이나 Google Sheets로 편집해도 됨. 저장할 때 **UTF-8 CSV**로 저장해야 함.

## 차트 보기

- **가장 쉬운 방법:** `docs/chart_offline.html`을 더블클릭 (데이터가 파일 안에 들어 있어 서버가 필요 없음. `build.py`를 돌릴 때마다 갱신)
- **로컬 서버:**
  - `python -m http.server -d docs 8000`을 실행
  - 브라우저에서 http://localhost:8000 을 염
- **GitHub Actions:** 파일을 올릴 때마다 `.github/workflows/check.yml`이 `validate.py`와 `build.py`를 돌려 데이터 오류를 검사함 (결과는 Actions 탭)
- **웹 공개 (선택):** 저장소를 Public으로 바꾸면 GitHub Pages로 `docs/`를 무료 게시할 수 있음. 그때 게시용 설정 파일을 추가

## 기록 원칙

- **설정값과 측정값 구분:** 같은 개념(예: dilution)이라도 분말 혼합비(설정값), EDS 조성(측정값), 면적비는 다른 기록으로 둠.
- **G·R은 계산값:** G, R은 측정할 수 없음. `evidence = computed`로 두고 모델과 보정 방법을 `mechanism_text`에 적음.
- **texture 지표 기록:** 극점도 최대, ODF 최대, IPF 최대 중 무엇인지 값과 함께 적음.
- **재수록은 새 실험이 아님:** 종설에 다시 실린 그림은 원 실험 1건으로 셈.
- **경로는 가설:** 차트에서 이어지는 경로는 실험 가설이지 검증된 물리 경로가 아님.

## 참고

- 권민 (2026). MatDREAMs, 재료종합실험 졸업논문, 서울대학교.
- Liu, Q. et al. (2025). Scripta Mater. 267, 116815. doi:10.1016/j.scriptamat.2025.116815
- Liu, Q. et al. (2025). Acta Mater. 297, 121307. doi:10.1016/j.actamat.2025.121307

## 차트 읽는 법

- 단계(INPUT → INTERMEDIATE ① → INTERMEDIATE ② → OUTPUT)마다 패널로 묶음.
- 한 단계를 건너뛰는 관계는 가운데 패널을 지나지 않고 패널 위·아래의 우회 통로로 돌아감.
- 주기율표의 주황 실선 = 그 원소 함량을 바꾼 비교가 기록됨, 주황 점선 = 함량이 공정·위치와 함께만 바뀌어 원소 효과가 분리되지 않음.

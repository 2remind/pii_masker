# 검토 중심 개편 (v2.0.0) 구현 계획

> **실행하는 쪽에게:** `C:\Dev\CLAUDE.md`의 지침에 따라 OMC `execute`에 이 문서의 경로를 넘겨 실행한다(superpowers의 실행 스킬은 쓰지 않는다). 작업은 순서대로 하고, 단계의 체크 상자(`- [ ]`)로 진행을 표시한다.

**Goal:** 저장하기 전에 놓친 후보를 한 창에서 확인하게 하고, 취소·임시 파일·라이선스 등 알려진 결함을 고친다.

**Architecture:** 탐지 엔진(`core/detectors`, `core/engine`)과 처리기(`handlers/`)는 살린다. 작업 흐름은 화면을 모르는 `core/job.py`로, 검토 목록은 `core/review.py`로 새로 만들고, `pii_masker.py`의 화면은 `ui/`로 나눈다. 작업 스레드 하나와 화면은 큐로만 이야기한다.

**Tech Stack:** Python 3.14, customtkinter 6.0, tkinterdnd2, PyMuPDF 2.1, lxml, openpyxl, winrt OCR, pytest, PyInstaller 6.19

**Spec:** `docs/superpowers/specs/2026-12-19-review-first-design.md` (먼저 읽는다)

## Global Constraints

- 작업 브랜치는 `main`에서 만든 `review-first`.
- 검토하지 않은 결과는 v1.1.0과 같아야 한다: xlsx·hwpx는 압축 안의 파일별 바이트, PDF는 글자와 150dpi 쪽 그림. 예외는 표의 잘못된 값 때문에 실패하던 한글 파일뿐이다.
- 탐지 규칙과 `data/` 사전은 바꾸지 않는다. `holdout`·`holdout2` 결과를 보고 규칙을 고치지 않는다.
- `core/`와 `handlers/`는 tkinter를 불러오지 않는다.
- PyMuPDF를 여러 스레드에서 동시에 쓰지 않는다. 화면이 쪽 그림을 그리는 동안 작업 스레드는 답을 기다린다.
- 원문이 남으면 저장하지 않는 잔존 검사를 약하게 하지 않는다.
- 오류 안내, 보고서, 로그, 시험 출력에 원문을 넣지 않는다. 시험에는 가상 데이터만 쓴다(공개 저장소).
- 원본 파일은 바꾸지 않는다. 인터넷은 새 버전 확인에만 쓴다.
- 작업마다 `python -m pytest -q` 전체가 통과해야 커밋한다.

## Review Focus

설계서에 직접 나오지 않지만 쓰다가 만나기 쉬운 경우다. 각 시험은 괄호 안의 작업에 넣었다.

1. 검토하는 동안 원본이 지워지거나 결과 폴더에 쓸 수 없게 됨 → 그 파일만 '실패', 나머지는 저장 (Task 6)
2. 모든 파일이 읽기에 실패함 → 검토 창 없이 끝나고 파일마다 이유가 보임 (Task 6)
3. 값이 1만 개인 명단의 검토 창 → 3초 안에 열림 (Task 9)
4. 이름이 같고 폴더가 다른 파일 두 개 → 검토 목록에서 따로 보이고 결과도 따로 저장 (Task 9)
5. 검토 창이 떠 있을 때 주 창을 닫음 → 멈추지 않고 종료 (Task 8)

## 파일 구조

| 파일 | 맡는 일 | 작업 |
|---|---|---|
| `tools/compare_v110.py` | v1.1.0과 결과 비교 | 1 |
| `core/version.py`, `core/output.py`, `core/report.py` | 이름·버전 / 저장 이름·임시 파일 / 보고서·대응표 | 2 |
| `handlers/hwpx_handler.py`, `handlers/pdf_handler.py` | 표 숫자, 사각형 중복 | 3 |
| `core/model.py`, `core/engine.py`, `core/sweep.py` | `decided`·`organisation`, 끈 값 지키기 | 4 |
| `core/review.py`, `core/detectors/context.py`, `handlers/base.py`, `handlers/xlsx_handler.py` | 검토 목록, 항목 이름, 칸 위치 | 5 |
| `core/job.py`, `core/pipeline.py` | 작업 흐름, 취소, 묶음 | 6 |
| `evaluation/review.py` | 검토 효과 측정 | 7 |
| `ui/app.py`, `ui/options_panel.py`, `ui/dialogs.py`, `ui/scan_review.py`, `core/settings.py`, `pii_masker.py` | 화면 | 8 |
| `ui/review_window.py` | 검토 창 | 9 |
| `LICENSE`, `THIRD_PARTY_NOTICES.txt`, `tools/make_notices.py`, `build.bat` | 라이선스, 빌드 | 10 |
| 문서, `version.json`, 화면 사진 | 마무리 | 11 |

---

### Task 1: v1.1.0 비교 도구

**Files:**
- Create: `tools/compare_v110.py`

**Interfaces:**
- Produces: `python tools/compare_v110.py` → 같으면 `같음 84/84`와 종료 코드 0, 다르면 다른 파일 이름과 부분 이름을 적고 1. 이후 작업이 회귀 확인에 쓴다.

- [ ] **Step 1: 도구 작성**

  `git archive v1.1.0`을 임시 폴더에 풀고, 옛 코드와 현재 코드를 각각 별도 파이썬 프로세스로 실행한다(같은 이름의 `core` 패키지가 섞이지 않게). 세트 3개(`tests/fixtures/corpus`, `holdout`, `holdout2`)의 xlsx·hwpx·pdf 84개를 `process_files([path], Options(), out)`로 처리한다. 세트별로 나눠 동시에 실행한다.
  비교: 상태와 안내 문구, xlsx·hwpx는 zip 항목 이름·순서·바이트, pdf는 `page.get_text()`와 `get_pixmap(dpi=150).samples`. 임시 폴더는 끝나면 지운다.

- [ ] **Step 2: 지금 코드로 확인**

  Run: `python tools/compare_v110.py`
  Expected: `같음 84/84`

- [ ] **Step 3: 도구가 차이를 잡는지 확인**

  `core/replacer.py`의 `MASK`를 잠시 `"□"`로 바꿔 실행하면 종료 코드 1과 다른 파일 목록이 나와야 한다. 되돌린 뒤 `git diff --stat`에 `core/`가 없는지 확인한다.

- [ ] **Step 4: 커밋** — `v1.1.0 결과와 비교하는 도구 추가`

### Task 2: 버전·저장·보고서 모듈 분리와 남은 임시 파일 정리

**Files:**
- Create: `core/version.py`, `core/output.py`, `core/report.py`, `tests/test_output.py`
- Modify: `core/pipeline.py`, `pii_masker.py`(상수 가져오기)

**Interfaces:**
- Produces:
  - `core.version`: `APP_NAME = "개인정보 비식별화 도우미"`, `VERSION`(이 작업에서는 `"1.1.0"`), `VERSION_INFO_SOURCE`, `SOURCE_URL = "https://github.com/2remind/pii_masker"`
  - `core.output`: `unique_path(folder, stem, extension) -> str`, `temporary_path(folder, extension) -> str`(`~작업중_{pid}`), `clean_leftovers(folder) -> int`(지운 개수)
  - `core.report`: `write_report(results, out_dir) -> str`, `write_mapping(mapping, path) -> str`. `core.pipeline`에서도 계속 가져올 수 있게 다시 내보낸다.

- [ ] **Step 1: 실패하는 시험 작성** (`tests/test_output.py`)

```python
def test_leftovers_of_dead_processes_are_removed(tmp_path):
    process = subprocess.Popen([sys.executable, "-c", "pass"])
    process.wait()
    dead = tmp_path / f"~작업중_{process.pid}.xlsx"
    numbered = tmp_path / f"~작업중_{process.pid}(2).pdf"
    mine = tmp_path / f"~작업중_{os.getpid()}.hwpx"
    others = [tmp_path / n for n in ("~작업중_abc.xlsx", f"~작업중_{process.pid}.docx", "a.xlsx")]
    for path in (dead, numbered, mine, *others):
        path.write_bytes(b"x")
    assert clean_leftovers(str(tmp_path)) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(p.name for p in (mine, *others))

def test_missing_folder_and_locked_file_are_ignored(tmp_path, monkeypatch):
    assert clean_leftovers(str(tmp_path / "none")) == 0
    (tmp_path / "~작업중_999999.xlsx").write_bytes(b"x")
    monkeypatch.setattr(os, "remove", Mock(side_effect=PermissionError))
    assert clean_leftovers(str(tmp_path)) == 0
```

- [ ] **Step 2: 실패 확인** — `python -m pytest tests/test_output.py -q` → `ModuleNotFoundError: core.output`
- [ ] **Step 3: 구현.** 이름 규칙은 `~작업중_(\d+)(\(\d+\))?\.(xlsx|xlsm|hwpx|pdf)`(대소문자 무시). 프로세스 확인은 `ctypes`의 `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)`과 `GetExitCodeProcess == STILL_ACTIVE`로 한다. 열 수 없고 오류가 `ERROR_ACCESS_DENIED`면 실행 중으로 본다.
- [ ] **Step 4: 통과 확인** — `python -m pytest -q` 전체 통과, `python tools/compare_v110.py` → `같음 84/84`
- [ ] **Step 5: 커밋** — `저장·보고서 코드를 나누고 남은 임시 파일을 정리하도록 개선`

### Task 3: 처리기 결함 수정

**Files:**
- Modify: `handlers/hwpx_handler.py` (`_read_section`), `handlers/pdf_handler.py` (`apply`)
- Test: `tests/test_hwpx.py`, `tests/test_pdf.py`

**Interfaces:**
- Produces: `hwpx_handler._number(value, default, minimum) -> int`

- [ ] **Step 1: 실패하는 시험 작성**

```python
@pytest.mark.parametrize("old,new", [
    (rb'colSpan="\d+"', b'colSpan=""'), (rb'rowSpan="\d+"', b'rowSpan="-1"'),
    (rb'colAddr="\d+"', b'colAddr="x"'), (rb'rowAddr="\d+"', b'rowAddr=""')])
def test_bad_table_numbers_do_not_fail_the_file(tmp_path, old, new):
    # factory.make_hwpx 로 만든 문서의 첫 표에서 값 하나만 바꿉니다. (factory.rewrite_zip)
    ...
    assert result.status != "실패" and "홍길동" not in factory.zip_text(result.output)

def test_same_spot_is_redacted_once(tmp_path, monkeypatch):
    # 표 안 글자는 탐지와 다시 찾기에서 두 번 잡힙니다.
    calls = []      # add_redact_annot 에 넘긴 (쪽, 사각형)
    ...             # tests/fixtures/corpus/pdf09_excel_contacts.pdf 처리
    assert len(calls) == 90         # v1.1.0: 180
    assert result.status != "실패"
```

- [ ] **Step 2: 실패 확인** — 앞 시험은 `실패`(ValueError), 뒤 시험은 `180 != 90`
- [ ] **Step 3: 구현**
  - `_number`: 정수로 바꿀 수 없으면 `default`, `minimum`보다 작으면 `minimum`. `rowAddr`·`colAddr`는 기본값이 줄·칸 순서이고 최소 0, `rowSpan`·`colSpan`은 기본값과 최소가 1.
  - PDF: `pages[number]`에 더하기 전에, 같은 쪽의 기존 사각형을 사방 0.5pt 넓힌 안에 완전히 들면 건너뛴다. 스캔 쪽의 확정 상자(`self.confirmed`)에는 적용하지 않는다.
- [ ] **Step 4: 통과 확인** — 전체 시험, `python tools/compare_v110.py` → `같음 84/84`. 30쪽 명단(4열 × 40행) 처리 시간을 전후로 재서 기록한다. 기준은 8초 이하(v1.1.0은 이 PC에서 12.6초)이며, 넘으면 `cProfile`로 원인을 보고 같은 결과를 내는 방법만 더한다.
- [ ] **Step 5: 커밋** — `한글 표의 잘못된 값과 PDF 중복 처리 수정`

### Task 4: 사용자가 끈 값 지키기

**Files:**
- Modify: `core/model.py`, `core/engine.py`(`detect`), `core/sweep.py`
- Test: `tests/test_sweep.py`(신규), `tests/test_engine.py`

**Interfaces:**
- Produces:
  - `Detection.decided: bool = False`, `Detection.organisation: bool = False`
  - `core.sweep.value_key(type_, original) -> tuple`(지금의 `_key`를 공개 이름으로)
  - `Sweeper(detections, replacer, options, extra_names=())` 인자는 그대로

- [ ] **Step 1: 실패하는 시험 작성** (`tests/test_sweep.py`). `d(text, on, decided, confidence=LOW, type_="name")`은 시험 안의 도우미다.

```python
def test_value_turned_off_is_protected_from_shorter_names():
    s = sweeper(d("김민", True, True), d("김민수", False, True))
    assert s.text("김민수 김민 담당") == "김민수 ■■ 담당"

def test_longer_value_still_masks_over_a_value_turned_off():
    s = sweeper(d("김민수", True, True), d("김민", False, True))
    assert s.text("김민수") == "■■■"

def test_low_confidence_value_turned_off_in_one_place_is_not_swept():
    s = sweeper(d("김하준", True, True), d("김하준", False, True))
    assert s.find("김하준") == []

def test_undecided_detections_behave_as_before():
    s = sweeper(d("김민", True, False), d("김민수", False, False))
    assert s.text("김민수") == "■■수"          # 검토하지 않은 결과는 v1.1.0과 같아야 함

def test_organisation_detections_are_marked():      # tests/test_engine.py
    doc = text_doc("○○학교 043-290-2000", "연락처: 010-1234-5678")
    flags = {x.original: x.organisation for x in detect(doc, Options(exclude_org=True))}
    assert flags == {"043-290-2000": True, "010-1234-5678": False}
```

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현**
  - `kept`: `not d.selected and (d.decided or d.confidence >= threshold)`
  - 꺼졌고 `decided`인 값 전체를 `_trie_pattern`(글자 사이 `_SPACE`)으로 정규식 **하나**로 묶는다. 값이 만 개여도 느려지지 않아야 하므로 값마다 정규식을 만들지 않는다. `find`에서 찾은 자리가 이 구간 안에 완전히 들면 `protected`처럼 건너뛴다.
  - `organisation`은 `detect`에서 `organisation(d)`가 참인 자리에 적는다.
- [ ] **Step 4: 통과 확인** — 전체 시험, `compare_v110` → `같음 84/84`
- [ ] **Step 5: 커밋** — `검토에서 끈 값을 저장할 때 지키도록 수정`

### Task 5: 검토 목록 만들기

**Files:**
- Create: `core/review.py`, `tests/test_review.py`
- Modify: `core/detectors/context.py`, `handlers/base.py`, `handlers/xlsx_handler.py`, `core/pipeline.py`

**Interfaces:**
- Consumes: Task 4의 `decided`, `organisation`, `value_key`
- Produces:
  - `core.pipeline.FileJob`(지금의 `_Job`): 새 칸 `base_options: Options`(사용자가 고른 설정), `skipped: bool = False`. `_analyze(path, options, ocr_progress=None) -> FileJob` 이름은 유지(시험과 `evaluation/`이 쓴다).
  - `BaseHandler.places(detection) -> list[str]`: 기본은 `[위치]`. 엑셀의 공유 문자열은 쓰는 칸마다 `시트!칸`.
  - `core.detectors.context.Headers(doc, detected_unit_ids)`, `.label(unit_id) -> str`(없으면 `""`)
  - `core.review`:

```python
MAYBE, AUTO, ORG = "maybe", "auto", "org"

@dataclass(eq=False)
class Spot:
    detection: Detection
    places: list[str]

@dataclass(eq=False)
class Group:
    zone: str
    type: str
    value: str
    spots: list[Spot]
    count: int                      # 속성: places 개수의 합
    state: bool | None              # 속성: 모두 켜짐 True, 모두 꺼짐 False, 일부 None
    def set(self, on: bool) -> None: ...

class FileReview:
    job: FileJob
    groups: list[Group]             # 문서에 나온 순서
    visited: bool
    def zone(self, name: str) -> list[Group]: ...
    @property
    def label(self) -> str: ...     # "확인 2" · "없음" · "스캔" · "건너뜀" · "실패"
    def value_text(self, group: Group, reveal: bool) -> str: ...
    def context_text(self, spot: Spot, reveal: bool) -> str: ...

def build_reviews(jobs: list[FileJob]) -> list[FileReview]: ...
def confirm(reviews: list[FileReview]) -> None: ...     # 목록의 모든 자리에 decided=True
```

- [ ] **Step 1: 실패하는 시험 작성** (`tests/test_review.py`). 엑셀은 `openpyxl`로 만들고 `_analyze`로 읽는다.

```python
def test_candidates_start_off_and_automatic_values_start_on(): ...
    # '성명|홍길동' 과 항목명 없는 본문 '김하준'
    # MAYBE: 김하준 state False / AUTO: 홍길동 state True / label == "확인 1"
def test_shared_string_counts_every_cell(): ...
    # factory.to_shared_strings 로 같은 이름을 5칸에 → spots 1개, count 5, places 에 "Sheet!A2" 등 5개
def test_candidate_places_found_by_searching_again_are_listed(): ...
    # '김하준' 과 '김하준이랑' → 같은 묶음 2자리, 모두 꺼짐
def test_place_that_will_be_swept_is_turned_on(): ...
    # 자동으로 가릴 이름이 낮은 신뢰도로 또 나온 자리 → AUTO, 켜짐
def test_organisation_phone_has_its_own_zone(): ...
    # exclude_org=True, 같은 번호가 '연락처' 칸과 '○○학교 …' 줄에 → AUTO 1묶음, ORG 1묶음, label "없음"이 아님
def test_scan_detections_are_not_listed(): ...          # 스캔만 있는 문서 → groups == [], label "스캔"
def test_text_candidates_of_a_scan_file_start_on(): ... # MAYBE 이면서 state True
def test_context_shows_label_then_value(): ...
    # '성명|홍길동' → "성명 | 홍○동", reveal=True → "성명 | 홍길동"
def test_context_uses_column_header_when_label_is_unknown(): ...
    # 1행 A1 에 제목만, 3행 '점검일|검수자', 아래에 같은 이름이 되풀이되는 열 → "검수자 | …"
def test_context_hides_other_detected_values(): ...
    # '홍길동 010-1234-5678' 의 이름 자리 → 번호도 "010-****-5678" 로
def test_context_is_cut_to_twelve_letters(): ...        # 앞뒤 12자, 잘린 쪽에 "…"
def test_confirm_marks_every_listed_place(): ...
```

  `_analyze` 결과를 `build_reviews` → 후보 켜기 → `confirm` → `_finish`로 저장하는 시험도 엑셀(공유 문자열)·한글·PDF(`factory.make_pdf`)마다 하나씩 쓴다. 켠 값은 사라지고 끈 값은 온전히 남아야 한다(`김민`/`김민수` 포함).

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현.** `build_reviews`가 파일마다 하는 순서는 다음과 같다.
  1. 스캔 쪽의 자리를 뺀다.
  2. `base_options` 기준으로 켜질 자리만 켠 사본으로 `Sweeper`를 만든다(원래 자리는 바꾸지 않는다). 기준을 넘고 기관 정보가 아니거나, 이 `Sweeper`가 덮는 자리는 **AUTO**로 하고 켠다.
  3. 남은 자리 중 `organisation`이면 **ORG**, 아니면 **MAYBE**. 켜짐 상태는 그대로 둔다(스캔 쪽이 있는 파일은 켜져 있음).
  4. MAYBE 값을 모두 켠 사본으로 `Sweeper`를 하나 더 만들어 모든 글자 덩어리에서 찾는다. 이미 있는 자리와 겹치지 않는 것을 신뢰도 `LOW`, 이유 `재검색`인 자리로 더하고 `handler.dedupe`를 거친다. 켜짐 상태는 들어갈 묶음을 따른다. 값이 `value_key`로 맞는 묶음이 없으면(성을 뺀 이름) 그 글자로 끝나는 이름 묶음에 넣는다.
  5. `(구역, value_key)`로 묶는다.
  - 일부만 보이기는 `Replacer(Options(), seed=0).replace(type_, text, "partial")`을 쓴다(지금 검토 화면과 같음).
  - 이름이 모인 열의 `reason`은 `이름이 모인 열(제목)`로 바꾼다. 제목이 없으면 지금 그대로 둔다. `라벨(…)`, `표 라벨(…)`, `이름이 모인 열(…)`의 괄호 안이 항목 이름이다.
  - `Headers.label`: 설계서 5절 '주변 글자'의 2번, 3번 순서. 표마다 한 번만 계산한다.
- [ ] **Step 4: 통과 확인** — 전체 시험, `compare_v110` → `같음 84/84`
- [ ] **Step 5: 커밋** — `검토 목록(묶음·구역·주변 글자) 추가`

### Task 6: 작업 흐름과 취소

**Files:**
- Create: `core/job.py`, `tests/test_job.py`
- Modify: `core/pipeline.py`, `handlers/base.py`, `handlers/pdf_handler.py`

**Interfaces:**
- Consumes: `FileJob`, `build_reviews`, `confirm`, `clean_leftovers`
- Produces:
  - `handlers.base.Cancelled(Exception)`, `BaseHandler.check_cancel`(인자 없는 함수, 기본은 아무 일도 안 함)
  - `core.pipeline.CANCELLED = "취소"`, `FileResult.candidates: int = 0`(가리지 않은 후보 묶음 수)
  - `core.job`:

```python
UNIT_LIMIT = 200_000

class BatchJob:
    def __init__(self, paths, options, out_dir, suffix=DEFAULT_SUFFIX, *, replacer=None,
                 progress=None, ocr_progress=None, review=None, page_review=None,
                 unit_limit=UNIT_LIMIT): ...
    def run(self) -> tuple[list[FileResult], Replacer]: ...   # 작업 스레드에서 부름
    def cancel(self) -> None: ...                             # 어느 스레드에서나

# progress(stage, done, total, path, result)   stage: "find" | "save", result 는 "save"가 끝났을 때만
# review(jobs: list[FileJob], number: int) -> bool   number: 나눈 작업이면 몇 번째인지(1부터), 나누지 않았으면 0. False 면 전체 취소
# page_review(path, views) -> boxes | None           지금과 같음

def list_review(ask) -> Callable[[list[FileJob], int], bool]
    # build_reviews → 보여 줄 묶음이 하나도 없으면 True → ask(reviews, number) → True 면 confirm
```

  - `process_files(...)`의 인자·결과·`progress` 부르는 방식은 v1.1.0과 같다. 안에서 `BatchJob`을 쓰고, 파일별 `review(path, document, detections)`는 `FileJob.skipped`를 적는 함수로 감싼다. 이때는 `decided`를 적지 않는다.

- [ ] **Step 1: 실패하는 시험 작성** (`tests/test_job.py`)

```python
def test_every_file_is_analysed_before_review_and_saved_after(): ...
    # 파일 2개, 사건 순서: find a, find b, review([a, b], 0), save a, save b
def test_large_work_is_split_by_unit_limit(): ...       # unit_limit=3, 작은 파일 3개 → review 번호 1, 2, …
def test_share_names_is_never_split(): ...              # share_names=True 면 review 한 번, 번호 0
def test_skipped_file_is_not_saved(): ...               # job.skipped=True → "건너뜀", 결과 파일 없음
def test_review_returning_false_cancels_everything(): ...  # 모두 "취소", 결과 폴더에 파일 없음
@pytest.mark.parametrize("step", ["extract", "detect", "apply", "save", "strings"])
def test_cancel_at_any_step_leaves_no_temporary_file(step): ...
    # 첫 파일은 저장 완료, 둘째 파일의 step 에서 cancel() → "완료", "취소", "~작업중" 파일 없음
def test_pdf_cancel_is_checked_between_pages(): ...     # 3쪽 PDF, 2번째 쪽에서 취소 → 3번째 쪽은 읽지 않음
def test_leftovers_are_cleaned_when_work_starts(): ...
def test_failure_after_review_affects_only_that_file(): ...  # Review Focus 1: save 가 PermissionError
def test_all_files_failing_skips_review(): ...          # Review Focus 2
def test_remaining_candidates_are_counted(): ...        # 검토 없이 후보 2묶음 → candidates == 2, 상태 "완료"
def test_core_and_handlers_do_not_import_tkinter(): ... # 새 프로세스에서 core.job 을 불러온 뒤 sys.modules 확인
```

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현**
  - `cancel()`은 `threading.Event`를 켠다. 확인은 파일 사이, `extract`·`detect`·`apply`·`save`·`strings`·`verify`의 앞, PDF의 `extract`와 `apply`의 쪽 사이에서 한다. `Cancelled`는 `_error_text`로 가지 않고 '취소'가 된다. 이름을 바꿔 저장을 마친 뒤에는 취소를 보지 않는다.
  - 묶음을 시작할 때와 끝낼 때 열린 처리기를 빠짐없이 `close()`한다(취소·실패 포함).
  - `candidates`: 저장한 파일에서 꺼져 있고, 기관 정보도 스캔 쪽도 아니고, 신뢰도가 `base_options` 기준보다 낮고, 최종 `Sweeper`가 덮지 않는 자리를 `value_key`로 묶은 개수.
  - 보고서 요약의 안내 칸 끝에 `가리지 않은 후보 N개`를 더한다(0이면 적지 않음).
- [ ] **Step 4: 통과 확인** — 전체 시험(기존 `test_pipeline.py`, `test_scan.py`는 고치지 않고 통과해야 함), `compare_v110` → `같음 84/84`
- [ ] **Step 5: 커밋** — `찾기·검토·저장 단계를 나누고 취소 추가`

### Task 7: 검토 효과 측정

**Files:**
- Create: `evaluation/review.py`, `docs/recall_review_result.md`(자동 생성)
- Modify: `evaluation/AGENTS.md`, `docs/recall.md`(표 한 개와 링크)

**Interfaces:**
- Consumes: `BatchJob`, `list_review`, `evaluation.scoring.classify`·`score`, `evaluation.measure.rate`

- [ ] **Step 1: 구현.** `python -m evaluation.review`가 세 세트를 처리한다. '올바른 검토자'는 MAYBE 묶음 중 `classify(...) == "correct"`인 것만 켜고 나머지는 그대로 둔다. 세트별로 검토 전·후 재현율, 파일당 후보 묶음의 중앙값과 최대, 저장 실패한 문서를 적는다.
- [ ] **Step 2: 실행** — Expected: 2차 검증용 전체 **95% 이상**(검토 전 77.4%), 저장 실패 0개. 미달이면 놓친 항목의 원인을 문서에 적고 사용자에게 알린다. 탐지 규칙은 고치지 않는다.
- [ ] **Step 3: 커밋** — `검토 화면을 썼을 때의 재현율 측정 추가`

### Task 8: 화면 나누기, 설정, 취소, 닫기

**Files:**
- Create: `ui/__init__.py`, `ui/app.py`, `ui/options_panel.py`, `ui/dialogs.py`
- Move: `scan_review.py` → `ui/scan_review.py` (`git mv`, 동작은 그대로)
- Modify: `pii_masker.py`(진입점 `main()`만 남김), `core/settings.py`
- Test: `tests/test_ui.py`, `tests/test_settings.py`

**Interfaces:**
- Consumes: `BatchJob`, `list_review`
- Produces:
  - `Settings.review_first: bool = True`(`review`는 없앤다. 옛 파일의 `review` 값은 읽지 않는다)
  - `ui.app.App(config_path=None, startup=True)`: 속성 `files`, `results`, `running`, `tree`, `out_dir`, `review_window`, `scan_review_window`, `start_button`, 메서드 `start(paths=None)`, `cancel()`은 시험이 쓰므로 이 이름으로 둔다.
  - `ui.options_panel.OptionsPanel(parent, settings, on_words)`: `apply_to(settings) -> None`
  - `ui.dialogs`: `WordsWindow`, `show_update(parent, info)`
  - 검토 창은 Task 9에서 만든다. 이 작업에서는 `App._ask_review(reviews, number, answer)`가 `ui.review_window.ReviewWindow`를 여는 자리만 정하고, 시험에서는 이 메서드를 바꿔 넣는다.

- [ ] **Step 1: 시험 작성.** 기존 `test_ui.py`는 가져오는 곳과 위젯 이름만 새 구조에 맞춘다. 더할 시험:

```python
def test_old_settings_turn_review_on_once(tmp_path): ...     # {"review": false} → review_first True, 사용자 사전은 유지
def test_start_button_becomes_cancel_while_running(app): ... # 처리 중 글자 "취소", 끝나면 "비식별화 시작"
def test_cancel_marks_remaining_files(app): ...              # 상태 "취소", 다시 시작할 수 있음
def test_candidates_are_shown_in_list(app): ...              # 검토 끔, 후보 2 → 탐지 칸 "1건 · 후보 2"
def test_closing_while_working_waits_then_exits(tmp_path): ...
    # 별도 프로세스로 App 을 띄워 저장 단계에서 닫기 → 10초 안에 종료, "~작업중" 파일 없음
def test_closing_while_review_is_open_exits(tmp_path): ...   # Review Focus 5, 별도 프로세스, 10초 안에 종료
```

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현**
  - 화면 글: `검토하고 저장 (권장)`, 처리 중 상태 글 `찾는 중 3/10 …`, `저장 중 3/10 …`, `취소하는 중…`.
  - 닫기: 처리 중이면 `처리 중입니다. 종료할까요?` → `cancel()` → 떠 있는 검토 창과 스캔 창을 닫고 답(`False`, `None`)을 보냄 → `withdraw()` → 작업 스레드가 끝나면 `destroy()`. 30초가 지나면 기다리지 않고 종료한다.
  - 나머지 화면 구성, 글, 크기는 지금과 같게 둔다.
- [ ] **Step 4: 통과 확인** — 전체 시험. `python pii_masker.py`로 창을 띄워 지금 화면 사진(`images/screenshot.png`)과 비교한다.
- [ ] **Step 5: 커밋** — `화면 코드를 나누고 취소와 안전한 종료 추가`

### Task 9: 검토 창

**Files:**
- Create: `ui/review_window.py`, `tests/test_review_window.py`
- Modify: `ui/app.py`(`_ask_review` 연결)

**Interfaces:**
- Consumes: `FileReview`, `Group`, `Spot`
- Produces: `ReviewWindow(parent, reviews, number, finish)`. `finish(True)` 저장, `finish(False)` 그만두기. 시험이 쓰는 이름: `files`(왼쪽 목록), `tree`(오른쪽 목록), `select_file(index)`, `toggle(row)`, `set_zone(zone, on)`, `skip_file()`, `reveal`(BooleanVar), `accept()`, `cancel()`

- [ ] **Step 1: 실패하는 시험 작성**

```python
def test_first_file_with_candidates_is_selected(): ...
def test_zones_are_listed_candidates_first(): ...        # 구역 제목: "확인 필요 2", "자동으로 가림 38", "남기기로 한 기관 정보 3"(접힘)
def test_toggling_group_and_single_place(): ...          # ☐ → ☑, 한 자리만 끄면 ◪ 와 안내 글, ◪ 를 누르면 ☑
def test_shared_string_places_toggle_together(): ...
def test_originals_are_hidden_until_revealed(): ...      # 시작할 때 트리 글자에 원문 없음, reveal 켜면 있음
def test_unvisited_candidates_ask_before_saving(monkeypatch): ...
    # askyesno 글에 "확인하지 않은 파일 1개에 후보 2개", False 면 창이 남음
def test_skip_file_can_be_undone(): ...                  # 목록 "건너뜀" ↔ "확인 2"
def test_empty_and_scan_files_show_a_message(): ...      # 설계서의 두 문구
def test_cancel_asks_then_finishes_false(monkeypatch): ...
def test_same_name_files_in_different_folders(): ...     # Review Focus 4: 두 줄, 이름 뒤에 폴더 이름
def test_ten_thousand_values_open_quickly(): ...         # Review Focus 3: 묶음 10,000개, 창 만들기 + update() 3초 미만
def test_review_to_saved_file(app): ...                  # 시작 → 후보 켜기 → 저장 → 결과에서 켠 값 없음, 끈 값 있음
```

- [ ] **Step 2: 실패 확인**
- [ ] **Step 3: 구현**
  - 배치와 문구는 설계서 5절. `number`가 1 이상이면 창 제목에 `(N번째 묶음)`을 붙인다.
  - 펼칠 때 자리 줄을 만든다(미리 만들지 않음). `<space>`로도 켜고 끈다.
  - 이름이 같은 파일은 이름 뒤에 ` — 폴더 이름`을 붙인다.
- [ ] **Step 4: 통과 확인** — 전체 시험. 가상 서식 4개(엑셀·한글·PDF·스캔 PDF)로 실제 창을 띄워 화면을 찍고, 글자가 잘리거나 겹치지 않는지 100%와 150% 배율로 본다.
- [ ] **Step 5: 커밋** — `여러 파일을 한 창에서 검토하는 화면 추가`

### Task 10: 라이선스, 고지, 빌드

**Files:**
- Create: `LICENSE`, `tools/make_notices.py`, `THIRD_PARTY_NOTICES.txt`, `tests/test_notices.py`
- Modify: `ui/dialogs.py`(`InfoWindow`), `ui/app.py`(아래쪽 `프로그램 정보`), `build.bat`, `README.md`(라이선스 절)

**Interfaces:**
- Produces: `ui.dialogs.InfoWindow(parent)`, `core.version.resource_path(name) -> str`(exe에서는 `sys._MEIPASS`)

- [ ] **Step 1:** `LICENSE`에 AGPL-3.0 전문을 넣는다. 원문은 설치된 `pymupdf` 패키지의 라이선스 파일이나 `https://www.gnu.org/licenses/agpl-3.0.txt`에서 가져온다.
- [ ] **Step 2:** `C:\Dev\cbe_pa_summary\tools\make_notices.py`를 본떠 만든다. 패키지: customtkinter, darkdetect, tkinterdnd2, pymupdf, lxml, openpyxl, et_xmlfile, pillow, packaging, typing_extensions, winrt-runtime과 쓰는 `winrt-*` 6개. 라이브러리에 함께 들어가는 것(MuPDF와 그 안의 외부 라이브러리, libxml2·libxslt, Tcl/Tk, tkdnd, Expat, libmpdec, OpenSSL)도 넣는다. 빌드한 뒤 `build\pii_masker\`의 목록(`PYZ-00.toc`, `PKG-00.toc`)과 대조해 빠진 패키지를 더하고 없는 패키지를 뺀다.
- [ ] **Step 3:** 시험 — 고지문에 목록의 모든 패키지 이름이 있음, `LICENSE` 첫 줄이 `GNU AFFERO GENERAL PUBLIC LICENSE`, 정보 창에 버전·`SOURCE_URL`·`AGPL-3.0`이 보임.
- [ ] **Step 4:** `build.bat`에 `--add-data "LICENSE;." --add-data "THIRD_PARTY_NOTICES.txt;."`와 `pdf_helper\build.bat`의 제외 목록을 넣는다. `lxml`, `openpyxl`, `et_xmlfile`은 제외하지 않는다. `--collect-all customtkinter`는 `--collect-data customtkinter`로 바꾼다.
- [ ] **Step 5:** 빌드해 크기를 적고(v1.1.0은 55,102,741바이트), 묶은 exe에서 엑셀·한글·PDF·스캔 PDF를 하나씩 추가 → 검토 → 저장하고 프로그램 정보를 연다. 실제 클릭이 필요하면 사용자에게 마우스와 키보드를 잠시 두라고 먼저 알리고 확인을 받는다.
- [ ] **Step 6: 커밋** — `AGPL-3.0 라이선스와 오픈소스 고지 추가, 빌드 크기 축소`

### Task 11: 문서와 버전

**Files:**
- Modify: `core/version.py`(`VERSION = "2.0.0"`), `version.json`, `README.md`, `docs/change.md`, `docs/progress.md`, `images/screenshot.png`, 모든 `AGENTS.md`(`ui/AGENTS.md` 신규)
- Create: `images/review.png`
- Test: `tests/test_settings.py`

- [ ] **Step 1: 시험** — `test_version_matches_version_json`: `json.load(version.json)["version"] == VERSION == "2.0.0"`
- [ ] **Step 2:** README에 새 사용 흐름(찾기 → 검토 → 저장), 검토 창 설명과 화면, 바뀐 옵션 이름과 기본값, 검토를 썼을 때의 재현율(Task 7 수치)과 한계를 적는다. '개발' 절의 폴더 표도 고친다.
- [ ] **Step 3:** 전체 시험, `compare_v110`(버전이 바뀌어도 결과는 같아야 함), 다시 빌드한 exe로 한 번 더 확인한다.
- [ ] **Step 4:** OMC `verify`와 `review`를 거친다. 지적을 고친 뒤 `review-first`를 커밋·푸시한다.
- [ ] **Step 5:** `main` 병합과 GitHub 릴리즈(`pii_masker_v2.0.0.exe`)는 **사용자가 정한다.** 순서는 `AGENTS.md`의 Manual Notes를 따른다.

# detectors

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-06

## Purpose
개인정보 탐지 단계입니다.

## Key Files
| File | 설명 |
|---|---|
| `patterns.py` | 1단계: 형식(정규식 + 검증) |
| `context.py` | 2단계: 라벨 문맥(같은 칸, 오른쪽 칸, 머리글 아래 열) |
| `propagate.py` | 3단계: 확정한 이름·번호를 문서 전체에서 재검색 |
| `names.py` | 4단계: 호칭·직위 기반 이름 추정 |
| `columns.py` | 열 내용으로 성명 열 판단 |
| `values.py` | 라벨 옆 값 검사(오탐 방지) |

## For AI Agents

### Working In This Directory
- 고친 뒤에는 `evaluation/`으로 재현율과 오탐을 다시 확인합니다.

### Testing Requirements
- `tests/test_patterns.py`, `test_context.py`, `test_name_columns.py`, `test_engine.py`, `test_recall_fixes.py`

## Dependencies

### Internal
- `core/model.py`, `core/data.py`, `core/normalize.py`, `core/patterns_util.py`

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.

# tests

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-20

## Purpose
pytest 시험입니다.

## Key Files
| File | 설명 |
|---|---|
| `conftest.py` | 공용 설정 |
| `factory.py` | 가상 데이터 시험 문서 생성 |
| `helpers.py` | 시험 도우미 |
| `test_*.py` | 기능별 시험 |
| `fixtures/` | `corpus`·`holdout`·`holdout2` 가상 서식과 `정답표.csv` |

## For AI Agents

### Working In This Directory
- 실제 개인정보를 쓰지 않습니다.
- `fixtures/corpus`는 `md_converter`의 결과 비교 자료로도 씁니다.

### Testing Requirements
- 저장소 최상위에서 `python -m pytest`

## Dependencies

### Internal
- `../core/`, `../handlers/`, `../evaluation/`, `../ui/`, `../tools/`

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.

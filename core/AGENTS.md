# core

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-06

## Purpose
파일 형식과 무관한 탐지 엔진, 대체값 생성, 일괄 처리입니다.

## Key Files
| File | 설명 |
|---|---|
| `pipeline.py` | 파일 하나의 분석·저장·잔존 검사, `process_files()` |
| `job.py` | 작업 흐름(찾기 → 검토 → 저장), 취소, 묶음 |
| `engine.py` | 탐지 단계 실행, 신뢰도 종합, 겹침 정리 |
| `model.py` | 처리기와 엔진의 공통 자료 구조 |
| `replacer.py` | 가리기·가명·부분 가리기. 한 작업 안에서 같은 원문은 같은 가명 |
| `sweep.py` | 숨은 위치까지 바꾸고 남았는지 검사 |
| `data.py` | `data/` 사전 읽기 |
| `normalize.py` | 라벨·글자 정규화 |
| `patterns_util.py` | 날짜·검증번호 계산 |
| `settings.py` | 옵션을 `config.json`에 저장 |
| `update.py` | 새 버전 확인 |
| `version.py` | 이름·버전·주소 |
| `output.py` | 저장 이름, 임시 파일 정리 |
| `report.py` | 결과 보고서, 대응표 |
| `review.py` | 저장 전 검토 목록(묶음·구역·주변 글자) |

## Subdirectories
| Directory | 설명 |
|---|---|
| `detectors/` | 탐지 4단계 (`detectors/AGENTS.md`) |

## For AI Agents

### Working In This Directory
- 결과에 이름·번호·주소·이메일 원문이 남으면 저장하지 않고 실패로 알리는 동작을 약화시키지 않습니다.
- 결과 보고서에는 원문을 기록하지 않습니다.

## Dependencies

### Internal
- `pipeline` → `handlers/`

### External
- openpyxl (보고서)

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.

# evaluation

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-06

## Purpose
가상 서식을 만들어 재현율을 재는 도구입니다. 배포 프로그램의 일부가 아닙니다.

## Key Files
| File | 설명 |
|---|---|
| `measure.py` | 비식별화 후 정답 표와 비교 |
| `scan.py` | 스캔본으로 바꿔 자동 제안 상자의 덮는 비율 측정 |
| `review.py` | 검토 화면을 썼을 때의 재현율 |
| `scoring.py` | 채점. 탐지 엔진 코드를 쓰지 않음 |
| `extract.py` | 채점용 글자 추출. 처리기와 따로 구현 |
| `corpus.py` | 가상 서식과 정답 표 생성 |
| `forms_xlsx.py, forms_hwpx.py, forms_pdf.py` | 가상 서식 |
| `holdout.py, holdout2.py` | 검증용 서식 |
| `people.py, plant.py, writers.py` | 가상 인물 생성, 값 심기, 파일 쓰기 |

## For AI Agents

### Working In This Directory
- `holdout`·`holdout2`의 결과를 보고 프로그램이나 해당 서식을 고치지 않습니다(검증용).
- 채점 코드는 처리기·탐지 엔진과 분리된 상태를 유지합니다.
- 측정 결과는 `docs/recall*.md`에 있습니다.

### Testing Requirements
- `tests/test_scoring.py`, `test_measure.py`, `test_corpus.py`

## Dependencies

### External
- lxml, openpyxl, pymupdf, pillow, numpy, pywin32

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.

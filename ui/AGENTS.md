# ui

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-20

## Purpose
tkinter(customtkinter) 화면입니다. 탐지·저장은 `core/`에 맡깁니다.

## Key Files
| File | 설명 |
|---|---|
| `app.py` | 주 화면, 작업 스레드 실행·취소·닫기 |
| `options_panel.py` | 오른쪽 옵션 |
| `review_window.py` | 저장 전 검토 창 |
| `scan_review.py` | 스캔 쪽 확인 창 |
| `dialogs.py` | 사용자 사전, 프로그램 정보, 새 버전 안내 |

## For AI Agents

### Working In This Directory
- 작업 스레드와 화면은 큐로만 이야기합니다. 작업 스레드에서 Tk를 건드리지 않습니다.
- 작업하는 동안 `gc.disable()`을 하고 화면 스레드에서만 수거합니다. 없애면 검토 창을 닫은 뒤 `alloc: invalid block`으로 가끔 죽습니다.
- 화면이 쪽 그림을 그리는 동안 작업 스레드는 답을 기다립니다(PyMuPDF를 동시에 쓰지 않음).

### Testing Requirements
- `tests/test_ui.py`, `test_review_window.py`

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.

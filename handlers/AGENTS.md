# handlers

**Parent context:** `../AGENTS.md`  
**Generated:** 2026-12-06 · **Updated:** 2026-12-20

## Purpose
파일 형식별 처리기입니다. 공통 인터페이스는 `extract()` → `apply()` → `save()` → `strings()`입니다. 취소(`Cancelled`, `check_cancel()`)와 값의 위치(`places()`)는 `base.py`에 있습니다.

## Key Files
| File | 설명 |
|---|---|
| `base.py` | 공통 인터페이스와 `HandlerError` |
| `xlsx_handler.py` | 엑셀 XML을 직접 고쳐 서식·그림·차트 보존 |
| `hwpx_handler.py` | 한글 OWPML XML 직접 수정 |
| `pdf_handler.py` | PDF 글자 좌표를 찾아 영구 삭제. 가명·부분 가리기 미지원 |
| `scan.py` | 스캔 쪽 판별, 가림 상자, 화면 좌표 계산 |
| `ocr.py` | Windows 내장 OCR과 좌표 변환 |
| `xmlzip.py` | xlsx·hwpx 공통 압축 XML 도구 |

## For AI Agents

### Working In This Directory
- 검게 덮기만 하지 말고 원문을 지웁니다.
- 숨긴 시트, 메모, 머리말, 문서 정보 같은 숨은 위치를 함께 처리합니다.

### Testing Requirements
- `tests/test_xlsx.py`, `test_hwpx.py`, `test_pdf.py`, `test_scan.py`, `test_ocr.py`

## Dependencies

### Internal
- `core/model.py`, `core/data.py`

### External
- lxml, pymupdf, pillow, winrt-*

## Manual Notes

이 제목 아래의 내용은 사람이 적은 것으로, 다시 생성할 때 보존합니다.

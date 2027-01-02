# moon_pseudonym

**Generated:** 2026-12-06 · **Updated:** 2026-12-20

## Purpose
엑셀(`.xlsx`·`.xlsm`)·한글(`.hwpx`)·PDF의 개인정보를 가명으로 바꾸거나 가린 새 파일을 만드는 Windows 프로그램(Moon 가명화)입니다. 모든 처리는 PC 안에서 합니다.

## Key Files
| File | 설명 |
|---|---|
| `moon_pseudonym.py` | 진입점. 버전은 `core/version.py` |
| `build.bat` | PyInstaller 빌드(`data` 폴더를 함께 묶음) |
| `build_all.bat`, `tools/build_all.py` | 필요한 도구를 확인한 뒤 exe와 스토어 MSIX를 한 번에 만듦. 끝나면 `dist\`에는 exe만, `dist\msix\`에는 `.msix`만 남기고 나머지는 `build\leftover\`로 옮김. 인증서 등록·스토어 제출은 하지 않음 |
| `tools/build_all.py`, `tools/make_msix.py`의 원본 | `dev` 저장소의 `# build`. 여기의 복사본은 직접 고치지 않음. 앱마다 다른 MSIX 값(이름·exe·아이콘·버전 파일·함께 넣는 파일)은 `msix/app.json` |
| `msix/identity.json` | 스토어 제품 ID(파트너센터 값과 같아야 함) |
| `moon_pseudonym.ico` | exe·창 아이콘(`tools/make_icon.py`가 생성). SVG 원본은 `dev`의 `# build/moon_icons.py`로 만듦 |
| `pytest.ini` | pytest 설정 |
| `requirements.txt` | 실행·시험·빌드 의존성 |
| `LICENSE`, `THIRD_PARTY_NOTICES.txt` | AGPL-3.0, 오픈소스 고지(`tools/make_notices.py`가 생성, exe에 묶음) |
| `.gitattributes` | 시험 문서는 줄바꿈 변환 없이 보관 |

## Subdirectories
| Directory | 설명 |
|---|---|
| `core/` | 탐지 엔진·대체값·일괄 처리 (`core/AGENTS.md`) |
| `ui/` | 화면: 주 화면·옵션·검토 창·스캔 쪽 확인, 공통 모양(`theme.py`) (`ui/AGENTS.md`) |
| `tools/` | v1.1.0 결과 비교(`compare_v110.py`), 고지문 생성(`make_notices.py`), 스토어 패키지(`make_msix.py`)·아이콘·스토어 화면 사진 |
| `handlers/` | 파일 형식별 처리기 (`handlers/AGENTS.md`) |
| `evaluation/` | 재현율 측정 도구 (`evaluation/AGENTS.md`) |
| `tests/` | pytest 시험 (`tests/AGENTS.md`) |
| `data/` | 항목명·성씨·지역명 등 사전. exe에 통째로 묶이므로 문서를 넣지 않음 |
| `docs/` | 진행 상황(`progress.md`), 버전 이력, 재현율 측정 보고, 스토어 등록 문구(`store_listing.md`), 개인정보처리방침, `specs/` 설계서 |
| `images/` | README 화면 사진 |

## For AI Agents

### Working In This Directory
- 문서 내용을 외부로 보내지 않습니다. 프로그램은 인터넷에 연결하지 않습니다. 업데이트 확인 기능은 넣지 않습니다(업데이트는 스토어로만).
- 원본 파일은 바꾸지 않습니다.
- 실제 업무 문서와 처리 결과, `config.json`은 커밋하지 않습니다.
- 라이브러리나 파이썬 버전을 바꾸면 `python tools/make_notices.py`를 다시 실행합니다.
- 버전 문자열은 `core/version.py`의 `VERSION`에 있습니다.

### Testing Requirements
- `pip install -r requirements.txt` 후 `python -m pytest`
- 화면 시험은 화면이 없는 환경에서 건너뜁니다.

## Dependencies

### External
- customtkinter, tkinterdnd2, pymupdf, lxml, openpyxl, pillow
- winrt-* (Windows 내장 OCR), pywin32·pyinstaller·pytest

## Manual Notes

- 작업 지침은 프로젝트 지침과, 로컬 PC 작업은 상위 작업 폴더의 `CLAUDE.md`(공통 지침, 별도 저장소)를 따릅니다.
- GitHub 릴리즈는 소스를 푸시한 뒤 그 커밋에서 빌드한 exe를 초안 릴리즈에 올리고 게시합니다.
- 릴리즈 파일 이름은 `moon_pseudonym_v버전.exe`입니다.
- 공개 저장소입니다. 시험 자료에는 가상 데이터만 씁니다.

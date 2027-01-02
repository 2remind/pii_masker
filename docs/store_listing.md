# Microsoft Store 등록 문구

파트너센터 제출 화면에 붙여 넣는 문구다. 값이 바뀌면(버전, 기능) 이 파일도 같이 고친다.

## 1. 제품 정보

| 항목 | 값 |
|---|---|
| 제품 이름(예약) | Moon 가명화 (Store ID 9PLCQ96STR5H) |
| 게시자 | 2remind |
| 카테고리 | 생산성 (Productivity) |
| 가격 | 무료 |
| 판매 시장 | 대한민국 |
| 검색 기능 | 공개 (스토어에서 검색됨) |
| 지원 언어 | 한국어 |
| 지원 연락처 | https://blog.2remind.workers.dev/privacy/moon-pseudonym/#contact |
| 웹사이트 | https://blog.2remind.workers.dev/programs/moon-pseudonym/ |
| 개인정보처리방침 URL | https://blog.2remind.workers.dev/privacy/moon-pseudonym/ |
| 개인정보 접근·수집·전송 질문 | 예(사용자가 고른 문서를 읽으므로). 방침 URL을 함께 낸다 |
| 키워드 (최대 7개) | 개인정보, 비식별화, 가명처리, 마스킹, 엑셀, 한글, PDF |

## 2. 짧은 설명 (최대 200자)

엑셀·한글 문서의 개인정보를 읽을 수 있는 가명으로 바꾸고 PDF는 가립니다. 문서를 밖으로 보내지 않고 내 컴퓨터에서만 처리합니다.

## 3. 설명

문서를 다른 사람에게 주거나 AI에 올리기 전에 개인정보를 가명으로 바꾸는 프로그램입니다. 파일을 창에 끌어다 놓으면 개인정보를 찾고, 검토 창에서 바뀔 값을 확인하고 고친 뒤 새 파일로 저장합니다. 원본은 바꾸지 않습니다. (예전 이름: 개인정보 비식별화 도우미)

※ 개인이 만든 비공식 프로그램이며 교육청 등 어느 기관과도 관련이 없습니다.

■ 주요 기능
- 대상: 엑셀(.xlsx·.xlsm), 한글(.hwpx), PDF(글자 PDF·스캔 PDF)
- 찾는 항목: 성명, 생년월일, 주민·외국인등록번호, 주소, 연락처, 이메일, 계좌번호 등
- 방식: 가명화, 가리기, 부분 가리기 (PDF는 가리기만)
- 저장 전 검토 창에서 바뀔 가명을 미리 보고 직접 고침
- 대응표를 불러오면 다음에도 같은 사람에게 같은 가명
- 대응표로 가명 문서(엑셀·한글)를 원문으로 되돌리기
- 밝은 화면·어두운 화면 지원
- 인터넷에 접속하지 않습니다.

■ 꼭 알아두실 점
- 자동 탐지는 100%가 아닙니다. 결과 파일을 직접 열어 확인한 뒤에 배포하세요.
- 가명으로 바꾼 문서도 개인정보일 수 있습니다. 밖으로 내보내기 전에 소속 기관의 기준을 확인하세요.
- 그림 안의 글자는 스캔 PDF 쪽을 빼고는 처리하지 않습니다.
- .hwp·.xls 파일은 .hwpx·.xlsx로 저장한 뒤 넣으세요.
- 스캔 PDF에는 Windows의 한국어 광학 문자 인식이 필요합니다.

■ 오픈소스
이 프로그램은 GNU AGPL-3.0 으로 배포하는 자유 소프트웨어입니다. 이 버전의 소스코드:
https://github.com/2remind/moon_pseudonym/releases/tag/v3.0.1

## 4. 새로운 기능

> • 아이콘을 새로 바꿨습니다. 기능은 같습니다.

## 5. 추가 사용 조건 (License terms)

> 이 프로그램은 GNU Affero General Public License v3.0 (AGPL-3.0)에 따라 사용 허가됩니다. 전문: https://www.gnu.org/licenses/agpl-3.0.html 소스코드: https://github.com/2remind/moon_pseudonym/releases/tag/v3.0.1

저작권 표시: `© 2026 2remind`

## 6. 스크린샷

`images/store/1-main.png`, `images/store/2-review.png`(1920×1080). `python tools/make_store_screenshots.py`가 README 화면 사진으로 만든다. 화면의 자료는 가상 데이터다.

## 7. 인증 참고사항

> No account or server is needed. Drag an .xlsx, .hwpx or .pdf file onto the window and press the start button (시작), then press the save button (선택대로 저장) in the review window. A new file is written into a folder next to the original. The app makes no network connections.

## 8. runFullTrust 기능 사유 (500자 이내)

> Win32 desktop app (Python, packaged with PyInstaller) packaged as MSIX; runFullTrust is required to run the exe. It reads only the files the user adds and writes new files to the folder the user chooses. It uses the built-in Windows OCR for scanned PDFs. No network connections.

## 9. 연령 등급 설문 (IARC)

생산성 앱이라 모든 항목에 "아니오"로 답한다. 예상 등급은 전체 이용가(3+).

## 10. 제출 전 확인

### 3.0.0 업데이트 (2027-01-01 제출)

- [x] 전체 시험 413개, 새 화면 사진 2장, Python 3.13(Tk 8.6)에서 `build_all`, 점검용 MSIX 설치 점검
- [x] GitHub v3.0.0 릴리즈, 블로그 방침 페이지(`/privacy/moon-pseudonym/`)
- [x] `msstore publish <msix 파일> -id 9PLCQ96STR5H --noCommit` → 문구·화면 사진 갱신 → `msstore submission publish`
- [ ] 게시 확인, 블로그 소개·변경 이력 반영

### 3.0.1 업데이트 (2027-01-02 제출)

- [x] 전체 시험 416개, 점검용 MSIX 업데이트 설치 점검(3.0.0 설정 이전)
- [x] GitHub v3.0.1 릴리즈, `msstore`로 패키지·문구·화면 사진 제출
- [ ] 게시 확인(스토어 제목 포함), 블로그 반영, 파트너센터의 지원·웹사이트·방침 주소를 새 블로그 주소로 변경

- [x] 제품 이름 예약(2026-12-20, 3개월 안에 제출해야 유지), `msix/identity.json` 입력
- [x] `review-first`를 `main`에 병합(2026-12-20)
- [x] 커밋·푸시한 코드에서 `build.bat` → `python tools/make_msix.py`
- [x] 점검용 MSIX 설치 점검(2026-12-20: 파일 4개 추가·검토·스캔 쪽 확인·저장·프로그램 정보·폴더 열기, 앱과 인증서 제거 확인)
- [x] GitHub v2.0.0 릴리즈 게시(2026-12-20), 개인정보처리방침 URL이 열린다

### 2.1.0 업데이트 제출 전

- [ ] 커밋·푸시한 코드에서 `build.bat` → `python tools/make_msix.py`
- [ ] GitHub v2.1.0 릴리즈 게시(AGPL 소스 공개. 설명·사용 조건의 주소가 열려야 한다)
- [ ] 새 화면 사진 2장으로 교체

## 11. 게시된 뒤

- `README.md`의 '다운로드 및 설치 방법'을 스토어 기준(`https://apps.microsoft.com/detail/<store_id>`)으로 고친다.

## 스토어 주소 변경 제출 (2027-01-02)

파트너센터에서 Submission 5을 인증에 제출했다. 바꾼 것은 속성의 주소 3칸뿐이다.

- 개인정보처리방침: https://blog.2remind.workers.dev/privacy/moon-pseudonym/
- 웹 사이트: https://blog.2remind.workers.dev/programs/moon-pseudonym/
- 지원 연락처: https://blog.2remind.workers.dev/privacy/moon-pseudonym/#contact

대시보드 이름은 앱 이름 관리에서 Moon 이름으로 바꿨다.

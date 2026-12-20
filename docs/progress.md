# 진행 상황 (2026-12-20, 세 번째 세션)

v2.0.0 '검토 중심 개편'의 **구현 계획 Task 1~11과 코드 리뷰까지 끝났다.** 남은 것은 exe 실제 클릭 점검, OFL 전문 추가, 그리고 사용자가 정할 `main` 병합·릴리즈다.

- 브랜치: `review-first` (`main`은 v1.1.0 그대로)
- 설계서: `docs/superpowers/specs/2026-12-19-review-first-design.md`, 계획: `docs/superpowers/plans/2026-12-19-review-first.md`

## 상태

- `python -m pytest -q` 363개 통과, `python tools/compare_v110.py` 84/84 같음.
- 닫기 오류(`alloc: invalid block`)는 해결: 작업 중 `gc.disable()`이 필요하다(끄면 80번 중 1번 재현, 켜면 360번 정상). 되돌리지 않는다.
- 화면은 100%·150% 배율(150%는 배율을 흉내 냄)에서 창 사진으로 확인했다.
- 리뷰에서 나온 검토 창 생성 실패 시 멈춤, 라이선스 고지 빈틈 등은 고쳤다. 고치지 않은 사소한 것: 모듈 사이의 `_` 함수 사용, `_on_scan` 중복, `_finished`의 안 쓰는 인자, 쓰지 않는 tkdnd DLL 4개.
- exe 크기 55.1MB → 41.4MB.

## 측정 결과

| 항목 | v1.1.0 | 지금 |
|---|---|---|
| 2차 검증용 재현율 (검토 후, 올바른 검토자) | 77.4% | 96.1% (목표 95%, `docs/recall_review_result.md`) |
| 30쪽 명단 PDF (4열×40행) | 14.6초 | 7.6~7.8초 (목표 8초 이하) |

## 설계·계획과 다르게 한 것 (마지막에 사용자에게 알릴 것)

- **PDF 쪽 그림 비교:** 겹친 사각형을 빼니 검은 사각형 가장자리의 흐린 점이 v1.1.0보다 조금 밝아졌다(글자는 같음). `compare_v110`은 65단계 이내로 밝아진 것만 같다고 본다.
- PDF 속도는 중복 제거만으로 부족해, 표의 칸을 채우는 반복(`_read_page`)도 같은 결과를 내는 방법으로 줄였다.
- 스캔 쪽이 있는 파일의 구역은, 고른 강도로 한 번 더 탐지해서 나눈다(`core/review.py`의 `_zones`). 적극적 탐지가 후보의 신뢰도를 올려 버리기 때문이다.
- 검토 창의 구역 `[모두 선택]`·`[모두 해제]`는 버튼 대신 구역 줄의 '주변 글자' 칸을 누르는 방식이다.

## 다음에 할 일

1. **exe 실제 클릭 점검** (Task 10 Step 5, Task 11 Step 3). 시작 전에 사용자에게 마우스·키보드를 잠시 두라고 알리고 확인을 받는다. 엑셀·한글·PDF·스캔 PDF를 추가 → 검토 → 저장하고 프로그램 정보를 연다. Tk는 실제 커서 위치를 보므로 창 메시지만 보내는 방식은 통하지 않았다.
2. **SIL OFL 1.1 전문**을 고지에 추가(MuPDF에 든 Noto 글꼴). `https://openfontlicense.org/documents/OFL.txt`를 내려받아(사용자 허락 필요) `tools/licenses/`에 두고 `tools/make_notices.py`에 더한 뒤 다시 빌드한다.
3. `main` 병합과 v2.0.0 GitHub 릴리즈(`pii_masker_v2.0.0.exe`)는 사용자가 정한다. 순서는 `AGENTS.md`의 Manual Notes를 따른다. `main`에 병합하면 `version.json`이 없어져 v1.1.0 사용자에게는 새 버전 안내가 뜨지 않는다. 
4. **Microsoft 스토어 배포** (2026-12-20 준비: `tools/make_msix.py`, `docs/store_listing.md`, `docs/privacy.md`, 아이콘). 이름 예약 완료(2026-12-20, Store ID 9PLCQ96STR5H, 3개월 안에 제출해야 유지), `msix/identity.json` 작성. 남은 것은 `docs/store_listing.md` 10·11절: 점검용 MSIX 설치 점검(사용자 확인), 릴리즈, 제출, README 다운로드 안내.

## 정한 것 (첫 세션, 그대로 유효)

| 내용 | 정한 사람 |
|---|---|
| 검토 중심으로 개편한다 | 사용자 |
| 검토는 기본으로 켠다. 기존 사용자도 업데이트한 뒤 한 번은 켜진 상태로 시작한다 | 클로드 제안, 설계서로 승인 |
| 후보는 꺼진 상태로 시작한다. 스캔 쪽이 있는 파일만 켜진 상태 | 위와 같음 |
| 엑셀에서 글자가 같은 칸은 함께 켜지고 꺼진다 | 위와 같음 |
| 확인하지 않은 파일이 있으면 저장 전에 묻되 막지 않는다 | 위와 같음 |
| 탐지 규칙과 사전은 바꾸지 않는다 | 위와 같음 |
| Python·customtkinter 유지, GitHub 릴리즈 유지 | 위와 같음 |
| 새 버전 확인 기능과 `version.json`은 제거. 업데이트는 스토어로만 (2026-12-20, 설계서의 '유지'를 대신함) | 사용자 |

## 다른 컴퓨터에서 이어서 하려면

```powershell
git -C C:\Dev pull
cd C:\Dev\pii_masker
git fetch
git switch review-first
git pull
python -m pip install -r requirements.txt
python -m pytest -q
```

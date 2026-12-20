# 진행 상황 (2026-12-20)

**v2.0.0을 `main`에 병합하고 GitHub 릴리즈를 게시했다**(`pii_masker_v2.0.0.exe`). 남은 것은 Microsoft 스토어 제출과 게시 후 README 다운로드 안내 수정이다(`docs/store_listing.md` 10·11절). 제출용 `dist/msix/pii_masker-2.0.0.msix`는 다른 컴퓨터에서는 `build.bat` → `python tools/make_msix.py`로 다시 만든다. 이름 예약은 2026-12-20부터 3개월 안에 제출해야 유지된다.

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

1. 파트너센터에서 첫 제출 작성(MSIX 업로드, `docs/store_listing.md` 문구, 스크린샷). 마지막 '스토어에 제출'은 사용자 승인 후.
2. 게시되면 `README.md`의 다운로드 안내를 스토어 기준으로 고친다(Store ID 9PLCQ96STR5H).
3. 사소한 것(선택): 하위 창 아이콘이 customtkinter 기본 아이콘, README 화면 사진의 제목 표시줄 아이콘이 옛 것.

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
git switch main
git pull
python -m pip install -r requirements.txt
python -m pytest -q
```

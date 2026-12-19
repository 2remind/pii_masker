# 검토 화면을 썼을 때의 재현율 (자동 생성)

`python -m evaluation.review` 가 만든 파일입니다. 표준 설정, 모두 가상 데이터입니다.
'올바른 검토자'는 '확인 필요' 묶음 중 개인정보인 것만 켜고 나머지는 그대로 둡니다. 실제 사람의 검토는 이보다 나쁠 수 있습니다.

| 문서 세트 | 문서 | 검토 전 | 검토 후 | 파일당 후보 묶음 (중앙값 / 최대) |
|---|---|---|---|---|
| 개발용 | 36 | 98.7% (1219/1235) | 99.8% (1232/1235) | 1.5 / 20 |
| 1차 검증용 | 24 | 96.4% (810/840) | 98.1% (824/840) | 2 / 8 |
| 2차 검증용 | 24 | 77.4% (597/771) | 96.1% (741/771) | 3 / 16 |

## 저장에 실패한 문서

없음

## 2차 검증용에서 검토 후에도 놓친 항목 (30건)

| 문서 | 유형 | 구분 | 서식 위치 | 값(가상) |
|---|---|---|---|---|
| hwpx01_transfer.hwpx | name | labeled | 전입 학생 | 근은수 |
| hwpx06_council.hwpx | name | labeled | 참석 위원 | 후우은 |
| hwpx08_evacuation.hwpx | name | labeled | 조원 | 해시선 |
| pdf06_excel_proctors.pdf | name | labeled | 교시 | 손예 |
| pdf06_excel_proctors.pdf | name | labeled | 교시 | 손예 |
| pdf06_excel_proctors.pdf | name | labeled | 교시 | 손예 |
| pdf06_excel_proctors.pdf | name | labeled | 교시 | 손예 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx01_food_check.xlsx | name | labeled | 영양사 확인 | 시지민 |
| xlsx07_expenses.xlsx | name | labeled | 채주 | 예우 |
| xlsx08_night_shift.xlsx | name | labeled | 2조 | 궁예온 |
| xlsx08_night_shift.xlsx | name | labeled | 2조 | 궁예온 |
| xlsx08_night_shift.xlsx | name | labeled | 2조 | 궁예온 |
| xlsx08_night_shift.xlsx | name | labeled | 대체 | 란민솔 |
| xlsx08_night_shift.xlsx | name | labeled | 대체 | 란민솔 |
| xlsx08_night_shift.xlsx | name | labeled | 대체 | 란민솔 |
| xlsx08_night_shift.xlsx | name | labeled | 대체 | 란민솔 |
| xlsx08_night_shift.xlsx | name | labeled | 대체 | 란민솔 |

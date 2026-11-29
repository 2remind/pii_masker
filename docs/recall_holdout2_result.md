# 재현율 측정 결과 (자동 생성)

`python -m evaluation.measure` 가 만든 파일입니다. 해석은 [recall.md](recall.md)를 보세요.

- 문서 24개, 정답 771건 (모두 가상 데이터)
- 재현율: 정답 가운데 결과 파일에서 알아볼 수 없게 된 비율

## 계획서 품질 목표

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 주민등록번호·전화·이메일 (목표 99%) | 100.0% (127/127) | 100.0% (127/127) |
| 항목명이 있는 값 (목표 95%) | 72.9% (466/639) | 95.3% (609/639) |
| 본문 이름 (목표 미정) | 66.7% (2/3) | 100.0% (3/3) |
| 전체 | 77.4% (597/771) | 96.1% (741/771) |

## 구분별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 형식 항목(번호·이메일) | 100.0% (127/127) | 100.0% (127/127) |
| 항목명이 있는 값 | 72.9% (466/639) | 95.3% (609/639) |
| 확인된 이름의 반복 | 100.0% (2/2) | 100.0% (2/2) |
| 본문 이름 (호칭·직위 있음) | 100.0% (1/1) | 100.0% (1/1) |
| 본문 이름 (호칭 없음) | 50.0% (1/2) | 100.0% (2/2) |

## 유형별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 성명 | 68.9% (386/560) | 94.6% (530/560) |
| 생년월일 | 100.0% (13/13) | 100.0% (13/13) |
| 주소 | 100.0% (41/41) | 100.0% (41/41) |
| 연락처 | 100.0% (125/125) | 100.0% (125/125) |
| 이메일 | 100.0% (2/2) | 100.0% (2/2) |
| 계좌번호 | 100.0% (30/30) | 100.0% (30/30) |

## 파일 형식별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 엑셀 | 71.1% (212/298) | 92.3% (275/298) |
| 한글 | 67.7% (63/93) | 96.8% (90/93) |
| PDF | 84.7% (322/380) | 98.9% (376/380) |

## 성명 표기별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 일반(3자) | 70.3% (336/478) | 100.0% (478/478) |
| 외자(2자) | 72.7% (16/22) | 77.3% (17/22) |
| 복성(4자) | 93.3% (14/15) | 100.0% (15/15) |
| 사전에 없는 성 | 28.6% (10/35) | 28.6% (10/35) |
| 외국인·영문 | 100.0% (10/10) | 100.0% (10/10) |
| 띄어 쓴 이름 | - | - |

## 문서별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| hwpx01_transfer.hwpx | 83.3% (5/6) | 83.3% (5/6) |
| hwpx02_pledge.hwpx | 50.0% (1/2) | 100.0% (2/2) |
| hwpx03_delivery.hwpx | 40.0% (2/5) | 100.0% (5/5) |
| hwpx04_appointment.hwpx | 90.0% (9/10) | 100.0% (10/10) |
| hwpx05_booking.hwpx | 100.0% (24/24) | 100.0% (24/24) |
| hwpx06_council.hwpx | 88.9% (8/9) | 88.9% (8/9) |
| hwpx07_contest.hwpx | 47.6% (10/21) | 100.0% (21/21) |
| hwpx08_evacuation.hwpx | 25.0% (4/16) | 93.8% (15/16) |
| pdf01_circular.pdf | 75.0% (3/4) | 100.0% (4/4) |
| pdf02_agreement.pdf | 57.1% (4/7) | 100.0% (7/7) |
| pdf03_shuttle.pdf | 100.0% (78/78) | 100.0% (78/78) |
| pdf04_grant.pdf | 100.0% (25/25) | 100.0% (25/25) |
| pdf05_excel_emergency.pdf | 100.0% (120/120) | 100.0% (120/120) |
| pdf06_excel_proctors.pdf | 0.0% (0/54) | 92.6% (50/54) |
| pdf07_excel_helpers.pdf | 100.0% (32/32) | 100.0% (32/32) |
| pdf08_excel_classes.pdf | 100.0% (60/60) | 100.0% (60/60) |
| xlsx01_food_check.xlsx | 0.0% (0/28) | 50.0% (14/28) |
| xlsx02_course_log.xlsx | 100.0% (20/20) | 100.0% (20/20) |
| xlsx03_kindergarten.xlsx | 100.0% (84/84) | 100.0% (84/84) |
| xlsx04_service_hours.xlsx | 50.0% (16/32) | 100.0% (32/32) |
| xlsx05_takeout.xlsx | 50.0% (10/20) | 100.0% (20/20) |
| xlsx06_clubs.xlsx | 100.0% (40/40) | 100.0% (40/40) |
| xlsx07_expenses.xlsx | 93.1% (27/29) | 96.6% (28/29) |
| xlsx08_night_shift.xlsx | 33.3% (15/45) | 82.2% (37/45) |

## 과잉 탐지

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 탐지 중 개인정보인 비율 | 99.8% (587/588) | 92.5% (681/736) |
| 개인정보가 아닌데 처리한 건수 | 1 | 55 |

### 과잉 탐지 목록 — 표준(기본) (많은 순 40개)

| 유형 | 글자 | 횟수 |
|---|---|---|
| name | 원아명 | 1 |

### 과잉 탐지 목록 — 적극적 (많은 순 40개)

| 유형 | 글자 | 횟수 |
|---|---|---|
| name | 사거리 | 7 |
| name | 예체능 | 4 |
| name | 전학을 | 1 |
| name | 공직자 | 1 |
| name | 정보를 | 1 |
| name | 사적으 | 1 |
| name | 서약자 | 1 |
| name | 기자재 | 1 |
| name | 현미경 | 1 |
| name | 사항을 | 1 |
| name | 사정에 | 1 |
| name | 조정할 | 1 |
| name | 예산안 | 1 |
| name | 성원이 | 1 |
| name | 예산의 | 1 |
| name | 설명해 | 1 |
| name | 원안대 | 1 |
| name | 편성표 | 1 |
| name | 주차장 | 1 |
| name | 경보가 | 1 |
| name | 조장의 | 1 |
| name | 안내에 | 1 |
| name | 위하여 | 1 |
| name | 기간은 | 1 |
| name | 주말은 | 1 |
| name | 계약자 | 1 |
| name | 감독자 | 1 |
| name | 조건을 | 1 |
| name | 주시기 | 1 |
| name | 도우미 | 1 |
| name | 우리밀 | 1 |
| name | 국내산 | 1 |
| name | 연수명 | 1 |
| name | 나래중 | 1 |
| name | 가온초 | 1 |
| name | 원아명 | 1 |
| name | 동행인 | 1 |
| name | 복지관 | 1 |
| name | 반출일 | 1 |
| name | 반출한 | 1 |

## 놓친 항목 — 표준 (174건)

| 문서 | 유형 | 구분 | 표기 | 서식 위치 | 값(가상) | 검토 후보 |
|---|---|---|---|---|---|---|
| hwpx01_transfer.hwpx | name | 항목명이 있는 값 | 사전에 없는 성 | 전입 학생 | 근은수 |  |
| hwpx02_pledge.hwpx | name | 항목명이 있는 값 | 일반(3자) | 서약자 | 김지주 | 예 |
| hwpx03_delivery.hwpx | name | 항목명이 있는 값 | 일반(3자) | 납품자 | 정건희 | 예 |
| hwpx03_delivery.hwpx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 박진아 | 예 |
| hwpx03_delivery.hwpx | name | 항목명이 있는 값 | 일반(3자) | 입회자 | 김수진 | 예 |
| hwpx04_appointment.hwpx | name | 항목명이 있는 값 | 복성(4자) | 본문 담당자 | 황보서미 | 예 |
| hwpx06_council.hwpx | name | 항목명이 있는 값 | 사전에 없는 성 | 참석 위원 | 후우은 |  |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 오건민 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 오건민 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 오건민 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 오건민 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 이연미 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 이연미 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 이연미 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 목소희 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 목소희 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 코치 | 목소희 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 인솔 책임자 | 박나안 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 사전에 없는 성 | 조원 | 해시선 |  |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 이지준 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 정시희 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 박나원 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 이준안 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 장성진 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 김도아 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 주상빈 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 선소아 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 표현우 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 서연율 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 김윤호 | 예 |
| pdf01_circular.pdf | name | 항목명이 있는 값 | 외자(2자) | 확인자 | 염도 | 예 |
| pdf02_agreement.pdf | name | 항목명이 있는 값 | 일반(3자) | 대리인 | 유서희 | 예 |
| pdf02_agreement.pdf | name | 항목명이 있는 값 | 일반(3자) | 담당 공무원 | 임하선 | 예 |
| pdf02_agreement.pdf | name | 항목명이 있는 값 | 일반(3자) | 감독자 | 박다주 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이유주 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이유주 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이유주 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이유주 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이유주 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 서세선 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 서세선 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 서세선 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 서세선 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 서세선 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박수미 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박수미 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박수미 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박수미 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박수미 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 가서아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 가서아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 가서아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 가서아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 가서아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이태수 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이태수 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이태수 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이태수 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 이태수 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 안예솔 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 안예솔 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 안예솔 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 안예솔 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 안예솔 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 채도경 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 채도경 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 채도경 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 채도경 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 유다혁 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 유다혁 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 유다혁 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 유다혁 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박다아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박다아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박다아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 박다아 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 장서빈 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 장서빈 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 장서빈 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 장서빈 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 외자(2자) | 교시 | 손예 |  |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 외자(2자) | 교시 | 손예 |  |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 외자(2자) | 교시 | 손예 |  |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 외자(2자) | 교시 | 손예 |  |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 전승영 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 전승영 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 전승영 | 예 |
| pdf06_excel_proctors.pdf | name | 항목명이 있는 값 | 일반(3자) | 교시 | 전승영 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 조지안 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 조지안 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 조지안 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 조지안 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 조지안 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 설우혁 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 설우혁 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 설우혁 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 설우혁 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 설우혁 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 한수준 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 한수준 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 한수준 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 일반(3자) | 검수자 | 한수준 | 예 |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx01_food_check.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 영양사 확인 | 시지민 |  |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 양수린 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 주우윤 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 승인 | 정수안 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 외자(2자) | 채주 | 예우 |  |
| xlsx07_expenses.xlsx | name | 본문 이름 (호칭 없음) | 일반(3자) | 메모 | 이경주 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 차나혁 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 차나혁 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 차나혁 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 2조 | 궁예온 |  |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 2조 | 궁예온 |  |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 2조 | 궁예온 |  |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 김세민 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 김세민 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 김세민 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 김현안 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 김현안 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 김현안 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 안윤원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 안윤원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 2조 | 안윤원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 김서원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 김서원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 김서원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 김서원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 김서원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 정민은 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 정민은 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 정민은 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 정민은 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대체 | 정민은 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 대체 | 란민솔 |  |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 대체 | 란민솔 |  |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 대체 | 란민솔 |  |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 대체 | 란민솔 |  |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 대체 | 란민솔 |  |

## 저장에 실패한 문서 — 표준

없음

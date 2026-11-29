# 재현율 측정 결과 — 수정 전 코드(커밋 d36a72d)

`python -m evaluation.measure` 가 만든 파일입니다. 해석은 [recall.md](recall.md)를 보세요.

- 문서 24개, 정답 771건 (모두 가상 데이터)
- 재현율: 정답 가운데 결과 파일에서 알아볼 수 없게 된 비율

## 계획서 품질 목표

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 주민등록번호·전화·이메일 (목표 99%) | 100.0% (127/127) | 100.0% (127/127) |
| 항목명이 있는 값 (목표 95%) | 35.1% (224/639) | 91.5% (585/639) |
| 본문 이름 (목표 미정) | 66.7% (2/3) | 100.0% (3/3) |
| 전체 | 46.0% (355/771) | 93.0% (717/771) |

## 구분별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 형식 항목(번호·이메일) | 100.0% (127/127) | 100.0% (127/127) |
| 항목명이 있는 값 | 35.1% (224/639) | 91.5% (585/639) |
| 확인된 이름의 반복 | 100.0% (2/2) | 100.0% (2/2) |
| 본문 이름 (호칭·직위 있음) | 100.0% (1/1) | 100.0% (1/1) |
| 본문 이름 (호칭 없음) | 50.0% (1/2) | 100.0% (2/2) |

## 유형별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 성명 | 27.9% (156/560) | 90.4% (506/560) |
| 생년월일 | 7.7% (1/13) | 100.0% (13/13) |
| 주소 | 100.0% (41/41) | 100.0% (41/41) |
| 연락처 | 100.0% (125/125) | 100.0% (125/125) |
| 이메일 | 100.0% (2/2) | 100.0% (2/2) |
| 계좌번호 | 100.0% (30/30) | 100.0% (30/30) |

## 파일 형식별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 엑셀 | 19.5% (58/298) | 87.6% (261/298) |
| 한글 | 52.7% (49/93) | 95.7% (89/93) |
| PDF | 65.3% (248/380) | 96.6% (367/380) |

## 성명 표기별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 일반(3자) | 29.9% (143/478) | 100.0% (478/478) |
| 외자(2자) | 31.8% (7/22) | 36.4% (8/22) |
| 복성(4자) | 20.0% (3/15) | 100.0% (15/15) |
| 사전에 없는 성 | 5.7% (2/35) | 5.7% (2/35) |
| 외국인·영문 | 10.0% (1/10) | 30.0% (3/10) |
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
| hwpx07_contest.hwpx | 0.0% (0/21) | 95.2% (20/21) |
| hwpx08_evacuation.hwpx | 0.0% (0/16) | 93.8% (15/16) |
| pdf01_circular.pdf | 75.0% (3/4) | 100.0% (4/4) |
| pdf02_agreement.pdf | 57.1% (4/7) | 100.0% (7/7) |
| pdf03_shuttle.pdf | 80.8% (63/78) | 97.4% (76/78) |
| pdf04_grant.pdf | 48.0% (12/25) | 88.0% (22/25) |
| pdf05_excel_emergency.pdf | 100.0% (120/120) | 100.0% (120/120) |
| pdf06_excel_proctors.pdf | 0.0% (0/54) | 92.6% (50/54) |
| pdf07_excel_helpers.pdf | 50.0% (16/32) | 100.0% (32/32) |
| pdf08_excel_classes.pdf | 50.0% (30/60) | 93.3% (56/60) |
| xlsx01_food_check.xlsx | 0.0% (0/28) | 50.0% (14/28) |
| xlsx02_course_log.xlsx | 100.0% (20/20) | 100.0% (20/20) |
| xlsx03_kindergarten.xlsx | 28.6% (24/84) | 92.9% (78/84) |
| xlsx04_service_hours.xlsx | 0.0% (0/32) | 96.9% (31/32) |
| xlsx05_takeout.xlsx | 0.0% (0/20) | 95.0% (19/20) |
| xlsx06_clubs.xlsx | 0.0% (0/40) | 90.0% (36/40) |
| xlsx07_expenses.xlsx | 48.3% (14/29) | 89.7% (26/29) |
| xlsx08_night_shift.xlsx | 0.0% (0/45) | 82.2% (37/45) |

## 과잉 탐지

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 탐지 중 개인정보인 비율 | 99.7% (355/356) | 92.3% (657/712) |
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

## 놓친 항목 — 표준 (416건)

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
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 신시은 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 박채솔 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 현서우 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 김다은 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 백예온 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 반건서 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 김세진 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 외자(2자) | 선수 | 신건 |  |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 손주우 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 선수 | 길다안 | 예 |
| hwpx07_contest.hwpx | name | 항목명이 있는 값 | 일반(3자) | 인솔 책임자 | 박나안 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 사전에 없는 성 | 조원 | 해시선 |  |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 이지준 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 정시희 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조장 | 조준민 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 박나원 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 이준안 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 장성진 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조장 | 강다준 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 김도아 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 주상빈 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 선소아 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조장 | 박진경 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 표현우 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 서연율 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조원 | 김윤호 | 예 |
| hwpx08_evacuation.hwpx | name | 항목명이 있는 값 | 일반(3자) | 조장 | 안진빈 | 예 |
| pdf01_circular.pdf | name | 항목명이 있는 값 | 외자(2자) | 확인자 | 염도 | 예 |
| pdf02_agreement.pdf | name | 항목명이 있는 값 | 일반(3자) | 대리인 | 유서희 | 예 |
| pdf02_agreement.pdf | name | 항목명이 있는 값 | 일반(3자) | 담당 공무원 | 임하선 | 예 |
| pdf02_agreement.pdf | name | 항목명이 있는 값 | 일반(3자) | 감독자 | 박다주 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 권승율 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 간서민 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 이윤은 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 외국인·영문 | 신청 아동 | 아리프 라흐만 |  |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 외국인·영문 | 신청 아동 | 왕웨이 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 신청 아동 | 궁윤선 |  |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 이진훈 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 김성아 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 나태훈 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 김유민 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 홍진주 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 박하율 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 김정희 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 일반(3자) | 신청 아동 | 옹건훈 | 예 |
| pdf03_shuttle.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 신청 아동 | 대성민 |  |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 수혜 학생 | 난진주 |  |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 진하희 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 김현율 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 권다율 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 강다주 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 외자(2자) | 추천 교사 | 황나 |  |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 박채경 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 승민안 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 외자(2자) | 수혜 학생 | 전세 |  |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 팽다민 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 홍성수 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 좌경연 | 예 |
| pdf04_grant.pdf | name | 항목명이 있는 값 | 일반(3자) | 수혜 학생 | 표세린 | 예 |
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
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 김나윤 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 복성(4자) | 도우미 | 황보동안 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 박동진 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 오현린 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 한소연 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 김하린 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 윤태솔 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 백건혁 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 김윤우 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 정현혁 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 노성안 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 장진안 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 황가빈 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 지성연 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 안시린 | 예 |
| pdf07_excel_helpers.pdf | name | 항목명이 있는 값 | 일반(3자) | 도우미 | 박가아 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 허현혁 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 강성혁 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 복성(4자) | 수강생 | 제갈나훈 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 김세아 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 이유율 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 박수온 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 외자(2자) | 수강생 | 최민 |  |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 육영솔 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 외자(2자) | 수강생 | 문도 |  |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 박민훈 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 전상영 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 정은희 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 권소주 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 정연혁 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 정승혁 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 주가혁 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 성민민 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 이진연 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 정은원 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 하채주 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 김건수 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 김준혁 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 수강생 | 란성안 |  |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 김우경 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 외자(2자) | 수강생 | 이채 |  |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 고현원 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 복성(4자) | 수강생 | 남궁하진 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 박가혁 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 우다솔 | 예 |
| pdf08_excel_classes.pdf | name | 항목명이 있는 값 | 일반(3자) | 수강생 | 이가온 | 예 |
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
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 원아명 | 상정연 |  |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2014-08-18 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 보호자1 | 쩐 반 남 |  |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 박우빈 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 임정미 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 원아명 | 사토 유키 |  |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2009-03-01 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 최지경 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 박현혁 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 김상원 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 유예아 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2016-01-03 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 하세선 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 심태희 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 김지서 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 양재희 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2010-08-23 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 허재서 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 최준진 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 김은희 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 복성(4자) | 원아명 | 선우승연 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2015-03-03 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 보호자1 | Sarah Johnson |  |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 정수은 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 이도민 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 김지현 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2016-03-21 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 김성경 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 박채은 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 민정수 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 황윤혁 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2018-11-27 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 전재경 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 박유안 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 김예빈 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 최서린 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2008-10-16 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 복성(4자) | 보호자1 | 제갈지율 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 맹소준 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 이상온 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 이연아 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2016-03-30 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 김민우 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 신예선 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 이경솔 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 엄동솔 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2009-04-10 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 이소은 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 김도주 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 김은준 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 원아명 | 윤나호 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2013-10-20 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 보호자1 | Michael Brown |  |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 보호자2 | NGUYEN VAN AN |  |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 귀가 동행인 | 이시경 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 복성(4자) | 원아명 | 제갈서아 | 예 |
| xlsx03_kindergarten.xlsx | birth | 항목명이 있는 값 |  |  | 2009-10-25 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자1 | 한진혁 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 일반(3자) | 보호자2 | 감지우 | 예 |
| xlsx03_kindergarten.xlsx | name | 항목명이 있는 값 | 복성(4자) | 귀가 동행인 | 제갈연율 | 예 |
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
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 노주수 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 이민진 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 박진빈 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 이영연 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 김수율 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 김경진 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 김정민 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 외자(2자) | 참여자 | 김시 |  |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 장승빈 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 방나주 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 반준현 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 이준솔 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 나승윤 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 빈진원 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 오상서 | 예 |
| xlsx04_service_hours.xlsx | name | 항목명이 있는 값 | 일반(3자) | 참여자 | 유태훈 | 예 |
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
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 최수수 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 강도희 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 박유린 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 김도안 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 김나선 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 이민미 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 감우온 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 반출한 사람 | 응우옌 티 흐엉 |  |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 문예영 | 예 |
| xlsx05_takeout.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반출한 사람 | 구연호 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 문나온 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반장 | 김준진 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 윤은호 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 최예온 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 김성준 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 고세경 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반장 | 권서빈 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 김유호 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 복성(4자) | 부원 | 황보유민 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 외자(2자) | 부원 | 조우 |  |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 안하율 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반장 | 한정서 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 윤지미 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 김세린 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 정승린 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 이나준 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 외자(2자) | 반장 | 정윤 |  |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 박윤안 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 장상현 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 온가민 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 장상윤 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반장 | 최윤안 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 이시율 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 이윤진 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 박지미 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 지도 | 후준현 |  |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반장 | 정승아 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 김태희 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 김현빈 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 석다훈 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 지도 | 근은서 |  |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 복성(4자) | 반장 | 선우소선 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 이수우 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 김건진 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 김경연 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 지도 | 제재윤 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 반장 | 정채우 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 필세영 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 복성(4자) | 부원 | 제갈예솔 | 예 |
| xlsx06_clubs.xlsx | name | 항목명이 있는 값 | 일반(3자) | 부원 | 윤예수 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 박경호 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 윤윤경 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 장윤진 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 채주 | 대동안 |  |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 서영연 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 이승주 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 김예선 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 김건연 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 김예윤 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 신수윤 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 복성(4자) | 채주 | 선우시린 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 외자(2자) | 채주 | 예우 |  |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 일반(3자) | 채주 | 김건원 | 예 |
| xlsx07_expenses.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 채주 | 알탄 체첵 |  |
| xlsx07_expenses.xlsx | name | 본문 이름 (호칭 없음) | 일반(3자) | 메모 | 이경주 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 김현온 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 김현온 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 김현온 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 황정혁 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 황정혁 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 황정혁 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 정건원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 정건원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 정건원 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 김서경 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 김서경 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 김서경 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 최세안 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 최세안 | 예 |
| xlsx08_night_shift.xlsx | name | 항목명이 있는 값 | 일반(3자) | 1조 | 최세안 | 예 |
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

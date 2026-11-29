# 재현율 측정 결과 (자동 생성)

`python -m evaluation.measure` 가 만든 파일입니다. 해석은 [recall.md](recall.md)를 보세요.

- 문서 24개, 정답 840건 (모두 가상 데이터)
- 재현율: 정답 가운데 결과 파일에서 알아볼 수 없게 된 비율

## 계획서 품질 목표

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 주민등록번호·전화·이메일 (목표 99%) | 100.0% (202/202) | 100.0% (202/202) |
| 항목명이 있는 값 (목표 95%) | 69.6% (437/628) | 94.6% (594/628) |
| 본문 이름 (목표 미정) | 75.0% (3/4) | 100.0% (4/4) |
| 전체 | 77.1% (648/840) | 96.0% (806/840) |

## 구분별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 형식 항목(번호·이메일) | 100.0% (202/202) | 100.0% (202/202) |
| 항목명이 있는 값 | 69.6% (437/628) | 94.6% (594/628) |
| 확인된 이름의 반복 | 100.0% (6/6) | 100.0% (6/6) |
| 본문 이름 (호칭·직위 있음) | 100.0% (2/2) | 100.0% (2/2) |
| 본문 이름 (호칭 없음) | 50.0% (1/2) | 100.0% (2/2) |

## 유형별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 성명 | 62.4% (318/510) | 93.3% (476/510) |
| 생년월일 | 100.0% (70/70) | 100.0% (70/70) |
| 주민·외국인등록번호 | 100.0% (16/16) | 100.0% (16/16) |
| 주소 | 100.0% (31/31) | 100.0% (31/31) |
| 연락처 | 100.0% (184/184) | 100.0% (184/184) |
| 이메일 | 100.0% (2/2) | 100.0% (2/2) |
| 계좌번호 | 100.0% (27/27) | 100.0% (27/27) |

## 파일 형식별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 엑셀 | 71.9% (264/367) | 94.0% (345/367) |
| 한글 | 86.4% (70/81) | 96.3% (78/81) |
| PDF | 80.1% (314/392) | 97.7% (383/392) |

## 성명 표기별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 일반(3자) | 64.9% (276/425) | 100.0% (425/425) |
| 외자(2자) | 34.6% (9/26) | 34.6% (9/26) |
| 복성(4자) | 66.7% (16/24) | 100.0% (24/24) |
| 사전에 없는 성 | 40.0% (10/25) | 40.0% (10/25) |
| 외국인·영문 | 70.0% (7/10) | 80.0% (8/10) |
| 띄어 쓴 이름 | - | - |

## 문서별

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| hwpx01_field_trip.hwpx | 71.4% (5/7) | 85.7% (6/7) |
| hwpx02_lost_item.hwpx | 20.0% (1/5) | 100.0% (5/5) |
| hwpx03_handover.hwpx | 80.0% (4/5) | 80.0% (4/5) |
| hwpx04_dispatch.hwpx | 85.7% (6/7) | 100.0% (7/7) |
| hwpx05_award_record.hwpx | 100.0% (6/6) | 100.0% (6/6) |
| hwpx06_allergy.hwpx | 96.9% (31/32) | 96.9% (31/32) |
| hwpx07_meeting_report.hwpx | 85.7% (6/7) | 100.0% (7/7) |
| hwpx08_prizes.hwpx | 91.7% (11/12) | 100.0% (12/12) |
| pdf01_announcement.pdf | 66.7% (2/3) | 100.0% (3/3) |
| pdf02_receipt.pdf | 80.0% (4/5) | 100.0% (5/5) |
| pdf03_participants.pdf | 85.7% (96/112) | 97.3% (109/112) |
| pdf04_proxy.pdf | 100.0% (7/7) | 100.0% (7/7) |
| pdf05_excel_staff.pdf | 100.0% (90/90) | 100.0% (90/90) |
| pdf06_excel_awards.pdf | 100.0% (50/50) | 100.0% (50/50) |
| pdf07_excel_fees.pdf | 100.0% (45/45) | 100.0% (45/45) |
| pdf08_excel_counsel.pdf | 25.0% (20/80) | 92.5% (74/80) |
| xlsx01_instructors.xlsx | 94.4% (34/36) | 100.0% (36/36) |
| xlsx02_bus.xlsx | 75.0% (54/72) | 83.3% (60/72) |
| xlsx03_inspection.xlsx | 50.0% (14/28) | 96.4% (27/28) |
| xlsx04_library.xlsx | 0.0% (0/20) | 85.0% (17/20) |
| xlsx05_budget.xlsx | 90.3% (28/31) | 93.5% (29/31) |
| xlsx06_freshmen.xlsx | 100.0% (75/75) | 100.0% (75/75) |
| xlsx07_staff.xlsx | 75.0% (42/56) | 96.4% (54/56) |
| xlsx08_volunteers.xlsx | 34.7% (17/49) | 95.9% (47/49) |

## 과잉 탐지

| 구분 | 표준(기본) | 적극적 |
|---|---|---|
| 탐지 중 개인정보인 비율 | 98.2% (648/660) | 91.9% (801/872) |
| 개인정보가 아닌데 처리한 건수 | 12 | 71 |

### 과잉 탐지 목록 — 표준(기본) (많은 순 40개)

| 유형 | 글자 | 횟수 |
|---|---|---|
| name | 개근상 | 4 |
| name | 봉사상 | 3 |
| name | 표창장 | 2 |
| name | 우수상 | 2 |
| name | 장려상 | 1 |

### 과잉 탐지 목록 — 적극적 (많은 순 40개)

| 유형 | 글자 | 횟수 |
|---|---|---|
| name | 백일장 | 7 |
| name | 개근상 | 4 |
| name | 봉사상 | 3 |
| name | 신고인 | 2 |
| name | 주시기 | 2 |
| name | 표창장 | 2 |
| name | 우수상 | 2 |
| name | 위 임 인 | 2 |
| name | 차멀미 | 1 |
| name | 신고서 | 1 |
| name | 인수서 | 1 |
| name | 인계자 | 1 |
| name | 인수자 | 1 |
| name | 제출해 | 1 |
| name | 사항은 | 1 |
| name | 예산의 | 1 |
| name | 기여함 | 1 |
| name | 성실한 | 1 |
| name | 동료의 | 1 |
| name | 모범이 | 1 |
| name | 추천자 | 1 |
| name | 조사자 | 1 |
| name | 복숭아 | 1 |
| name | 조정안 | 1 |
| name | 기록자 | 1 |
| name | 장려상 | 1 |
| name | 주민의 | 1 |
| name | 기회를 | 1 |
| name | 위하여 | 1 |
| name | 도자기 | 1 |
| name | 정보화 | 1 |
| name | 정원을 | 1 |
| name | 추첨으 | 1 |
| name | 서류를 | 1 |
| name | 신청에 | 1 |
| name | 권한을 | 1 |
| name | 위임인 | 1 |
| name | 지급액 | 1 |
| name | 강사명 | 1 |
| name | 사항이 | 1 |

## 놓친 항목 — 표준 (192건)

| 문서 | 유형 | 구분 | 표기 | 서식 위치 | 값(가상) | 검토 후보 |
|---|---|---|---|---|---|---|
| hwpx01_field_trip.hwpx | name | 항목명이 있는 값 | 일반(3자) | 지도교사 | 이재주 | 예 |
| hwpx01_field_trip.hwpx | name | 항목명이 있는 값 | 사전에 없는 성 | 인솔 책임 | 증민율 |  |
| hwpx02_lost_item.hwpx | name | 항목명이 있는 값 | 일반(3자) | 신고인 | 최소희 | 예 |
| hwpx02_lost_item.hwpx | name | 항목명이 있는 값 | 일반(3자) | 서명란 | 최소희 | 예 |
| hwpx02_lost_item.hwpx | name | 항목명이 있는 값 | 일반(3자) | 습득자 | 유현윤 | 예 |
| hwpx02_lost_item.hwpx | name | 항목명이 있는 값 | 일반(3자) | 인계 받은 사람 | 최나우 | 예 |
| hwpx03_handover.hwpx | name | 항목명이 있는 값 | 사전에 없는 성 | 입회자 | 상정영 |  |
| hwpx04_dispatch.hwpx | name | 항목명이 있는 값 | 복성(4자) | 협조자 | 황보도호 | 예 |
| hwpx06_allergy.hwpx | name | 항목명이 있는 값 | 사전에 없는 성 | 보건교사 | 뇌승율 |  |
| hwpx07_meeting_report.hwpx | name | 항목명이 있는 값 | 일반(3자) | 기록자 | 황유온 | 예 |
| hwpx08_prizes.hwpx | name | 항목명이 있는 값 | 외국인·영문 | 수상자 | 왕웨이 | 예 |
| pdf01_announcement.pdf | name | 본문 이름 (호칭 없음) | 일반(3자) | 문의처 | 최현은 | 예 |
| pdf02_receipt.pdf | name | 항목명이 있는 값 | 일반(3자) | 발급 담당 | 유정빈 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 창재서 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 장동수 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 형우민 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 최주린 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 임태진 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 오지아 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 참여 학생 | 증건은 |  |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 이윤윤 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 외자(2자) | 참여 학생 | 고상 |  |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 복성(4자) | 참여 학생 | 선우예호 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 김우빈 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 김민안 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 김서경 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 외자(2자) | 참여 학생 | 고성 |  |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 남승희 | 예 |
| pdf03_participants.pdf | name | 항목명이 있는 값 | 일반(3자) | 참여 학생 | 음서수 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 이은율 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 이유희 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 김하경 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 조진안 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 학부모 | 궁정희 |  |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 이소혁 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 서우수 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 복성(4자) | 학부모 | 황보다온 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 강동훈 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 백유훈 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 최영온 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 김하연 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 이승호 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 복성(4자) | 학부모 | 제갈세훈 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 천현아 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 복성(4자) | 학생 | 제갈서민 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 김경준 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 이윤율 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 복성(4자) | 학생 | 선우재수 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 김나진 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 김소수 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 임준원 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 장영아 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 외국인·영문 | 상담 교사 | NGUYEN VAN AN |  |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 김진현 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 이수주 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 김상호 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 외자(2자) | 학생 | 유성 |  |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 이지연 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 박민안 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 김나현 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 김시선 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 정윤미 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 홍가온 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 정은민 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 김채린 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 학생 | 란준미 |  |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 유소윤 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 장시영 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 하유율 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 남영현 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 송세솔 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 이세진 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 장하윤 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 양소온 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 이세영 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 학부모 | 근세수 |  |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 복성(4자) | 상담 교사 | 선우도은 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 신동우 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 신진호 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 정민현 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 김민현 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 전도온 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 안정영 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 박건솔 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학부모 | 목세안 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 장태린 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 학생 | 박재호 | 예 |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 사전에 없는 성 | 학부모 | 묵유훈 |  |
| pdf08_excel_counsel.pdf | name | 항목명이 있는 값 | 일반(3자) | 상담 교사 | 한상연 | 예 |
| xlsx01_instructors.xlsx | name | 항목명이 있는 값 | 일반(3자) | 강사명 | 당지혁 | 예 |
| xlsx01_instructors.xlsx | name | 항목명이 있는 값 | 일반(3자) | 강사명 | 용하온 | 예 |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 일반(3자) | 탑승 지도 | 정우선 | 예 |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 일반(3자) | 탑승 지도 | 정우선 | 예 |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 일반(3자) | 탑승 지도 | 정우선 | 예 |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 일반(3자) | 탑승 지도 | 정우선 | 예 |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 일반(3자) | 탑승 지도 | 정우선 | 예 |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 일반(3자) | 탑승 지도 | 정우선 | 예 |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김건 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김건 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김건 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김건 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김건 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김건 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김영 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김영 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김영 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김영 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김영 |  |
| xlsx02_bus.xlsx | name | 항목명이 있는 값 | 외자(2자) | 탑승 지도 | 김영 |  |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 장민민 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 송영우 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 김채안 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 송진영 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 박수호 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 윤유율 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 평나은 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 권연서 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 김도경 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 정상혁 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 확인 | 후채율 |  |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 박경진 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 김정서 | 예 |
| xlsx03_inspection.xlsx | name | 항목명이 있는 값 | 일반(3자) | 확인 | 주다훈 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 김유민 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 외국인·영문 | 대출자 | Emily Carter |  |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 김지희 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 외자(2자) | 대출자 | 송시 |  |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 장은경 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 강연은 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 임재빈 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 대출자 | 대정경 |  |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 이유수 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 하민경 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 홍민민 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 윤건희 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 박승율 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 신수온 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 유준안 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 허우우 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 안승서 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 박건아 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 박현수 | 예 |
| xlsx04_library.xlsx | name | 항목명이 있는 값 | 일반(3자) | 대출자 | 손은영 | 예 |
| xlsx05_budget.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 담당 | 대영연 |  |
| xlsx05_budget.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 담당 | 해예진 |  |
| xlsx05_budget.xlsx | name | 항목명이 있는 값 | 일반(3자) | 머리글 출력자 | 정나아 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 최동호 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 강태희 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 김진원 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 송성현 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 장민훈 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 복성(4자) | 비상 연락 가족 | 제갈주영 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 김경경 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 박시원 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 김윤우 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 비상 연락 가족 | 난동안 |  |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 김승연 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 김수혁 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 일반(3자) | 비상 연락 가족 | 빈민우 | 예 |
| xlsx07_staff.xlsx | name | 항목명이 있는 값 | 외자(2자) | 비상 연락 가족 | 박영 |  |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 변윤수 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 전윤선 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 김준율 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 정가은 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 성준은 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 이상린 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 정상우 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 신예율 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 정승준 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 김성솔 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 이건선 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 주주율 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 조민선 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 박성진 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 이경원 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 최진윤 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 김경은 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 김준혁 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 우가훈 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 최도희 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 이가원 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 윤현우 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 오영민 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 김준희 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 왕예솔 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 봉사자 | 초우우 |  |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 황서아 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 오가원 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 윤서연 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 사전에 없는 성 | 봉사자 | 시연서 |  |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 자녀명 | 이지민 | 예 |
| xlsx08_volunteers.xlsx | name | 항목명이 있는 값 | 일반(3자) | 봉사자 | 배나주 | 예 |

## 저장에 실패한 문서 — 표준

없음

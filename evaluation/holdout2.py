"""검증용 새 서식 24종 (2차). 열 내용 판단을 넣고 수정을 동결한 뒤에 만들었습니다.
이 결과를 보고는 프로그램도 서식도 고치지 않습니다."""
from evaluation.writers import Page, P, T, write_hwpx, write_xlsx


def _pick(s, values):
    return s.people.random.choice(values)


def _team(s, count, note):
    return [s.name(note=note) for _ in range(count)]


def _rotate(s, people, index, note):
    """처음에는 심어 둔 이름을, 다시 쓸 때는 반복으로 기록합니다."""
    name = people[index % len(people)]
    return name if index < len(people) else s.again(name, "labeled", note)


# ───────────────────────── 엑셀 8종 ─────────────────────────
def food_check(s, path):
    checkers = _team(s, 3, "검수자")
    rows = [["3월 학교급식 식재료 검수 일지"],
            ["검수일", "식재료", "납품 업체", "수량(kg)", "검수자", "영양사 확인"]]
    keeper = s.name(note="영양사 확인")
    for i in range(14):
        rows.append([f"3. {i + 2}.",
                     _pick(s, ["친환경 쌀", "우리밀 국수", "무항생제 달걀", "제철 나물", "국내산 두부"]),
                     _pick(s, ["한솔식품", "청원유통", "나래농산", "다온축산"]), 10 + i,
                     _rotate(s, checkers, i, "검수자"),
                     keeper if i == 0 else s.again(keeper, "labeled", "영양사 확인")])
    write_xlsx(path, {"title": "검수", "rows": rows, "merge": ["A1:F1"]})


def course_log(s, path):
    rows = [["이수번호", "소속 학교", "직위", "성함", "이수 시간", "연수명"]]
    for i in range(1, 21):
        rows.append([f"2027-{i:03d}", _pick(s, ["가온초", "나래중", "다온고", "새솔초"]),
                     _pick(s, ["교사", "교감", "주무관"]), s.name(note="성함"), _pick(s, [15, 30]),
                     _pick(s, ["마음챙김 과정", "디지털 역량", "안전 지도", "회계 기초"])])
    write_xlsx(path, {"title": "이수 대장", "rows": rows})


def kindergarten(s, path):
    rows = [["반 이름", "원아명", "생년월일", "보호자1", "연락처1", "보호자2", "연락처2", "귀가 동행인"]]
    for _ in range(12):
        rows.append([_pick(s, ["햇살반", "새싹반", "열매반"]), s.name(note="원아명"),
                     s.birth_date(young=True), s.name(note="보호자1"), s.phone(),
                     s.name(note="보호자2"), s.phone(), s.name(note="귀가 동행인")])
    write_xlsx(path, {"title": "원아 명단", "rows": rows})


def service_hours(s, path):
    guides = _team(s, 2, "지도")
    rows = [["봉사 날짜", "활동 장소", "참여자", "인정 시간", "지도"]]
    for i in range(16):
        rows.append([f"2027-04-{i + 1:02d}",
                     _pick(s, ["시립 도서관", "노인 복지관", "하천 둘레길", "동물 보호소"]),
                     s.name(note="참여자"), _pick(s, [2, 3, 4]), _rotate(s, guides, i, "지도")])
    write_xlsx(path, {"title": "봉사 시간", "rows": rows})


def takeout(s, path):
    rows = [["물품 반출 대장"], ["반출일", "물품명", "수량", "반출한 사람", "받는 곳", "승인"]]
    approver = s.name(note="승인")
    for i in range(10):
        rows.append([f"2027-05-{i + 1:02d}",
                     _pick(s, ["이동식 앰프", "천막", "접이식 의자", "무선 마이크", "발전기"]), 1 + i % 4,
                     s.name(note="반출한 사람"),
                     _pick(s, ["마을 회관", "체육 공원", "청소년 센터"]),
                     approver if i == 0 else s.again(approver, "labeled", "승인")])
    write_xlsx(path, {"title": "반출", "rows": rows, "merge": ["A1:F1"]})


def clubs(s, path):
    rows = [["동아리", "지도", "반장", "부원1", "부원2", "부원3", "활동 장소"]]
    for club in ["천체 관측", "연극", "로봇", "합창", "생태 탐사", "신문", "배드민턴", "요리"]:
        rows.append([club, s.name(note="지도"), s.name(note="반장"), s.name(note="부원"),
                     s.name(note="부원"), s.name(note="부원"),
                     _pick(s, ["시청각실", "음악실", "과학실", "체육관", "가사실"])])
    write_xlsx(path, {"title": "편성표", "rows": rows})


def expenses(s, path):
    rows = [["결의번호", "채주", "사업명", "금액", "입금 계좌", "지급일"]]
    for i in range(1, 15):
        rows.append([f"지출-{i:03d}", s.name(note="채주"),
                     _pick(s, ["방과후 운영", "시설 보수", "도서 구입", "현장 체험"]), 30000 * i,
                     s.account(), "2027-06-10"])
    write_xlsx(path, {"title": "지출", "rows": rows,
                      "comments": {"B2": f"{s.name('body_bare', note='메모')} 확인 후 지급"}})


def night_shift(s, path):
    first, second = _team(s, 5, "1조"), _team(s, 5, "2조")
    backup = _team(s, 3, "대체")
    rows = [["근무일", "1조", "2조", "대체", "비고"]]
    for i in range(15):
        rows.append([f"7. {i + 1}.", _rotate(s, first, i, "1조"), _rotate(s, second, i, "2조"),
                     _rotate(s, backup, i, "대체"), _pick(s, ["", "", "방학 중", "공휴일"])])
    write_xlsx(path, {"title": "야간 근무", "rows": rows})


# ───────────────────────── 한글 8종 ─────────────────────────
def transfer(s, path):
    student, guardian = s.name(note="전입 학생"), s.name(note="법정대리인")
    write_hwpx(path, [
        P("전 학 신 청 서"),
        T([["전입 학생", student, "생년월일", s.birth(young=True)],
           ["법정대리인", guardian, "휴대전화", s.phone()],
           ["새 주소", (s.address(), 3, 1)],
           ["이전 학교", "가온초등학교", "전입 사유", "가족 이사"]]),
        P("위와 같이 전학을 신청합니다."),
        P(f"신청인  {s.again(guardian, 'labeled', '서명란')}  (인)"),
        P("나래초등학교장 귀하"),
    ])


def pledge(s, path):
    person = s.name(note="서약자")
    write_hwpx(path, [
        P("청 렴 서 약 서"),
        P("나는 공직자로서 법령을 준수하고 직무를 공정하게 수행하겠습니다."),
        P("첫째, 직무와 관련하여 금품이나 향응을 받지 않겠습니다."),
        P("둘째, 업무상 알게 된 정보를 사적으로 이용하지 않겠습니다."),
        P("2027년 1월 4일"),
        P(f"소속: 시설과    직급: 7급    서약자: {person}  (서명)"),
        P(f"확인자: {s.name(note='확인자')}  (서명)"),
    ])


def delivery(s, path):
    write_hwpx(path, [
        P("물품 인수 확인서"),
        T([["계약 건명", ("과학실 실험 기자재 구입", 3, 1)],
           ["납품 업체", "한빛과학", "대표", s.name(note="대표")],
           ["납품자", s.name(note="납품자"), "연락처", s.phone()],
           ["검수자", s.name(note="검수자"), "입회자", s.name(note="입회자")]]),
        T([["품명", "규격", "수량"], ["현미경", "400배", "12"], ["전자저울", "0.1g", "8"],
           ["비커 세트", "5종", "30"]]),
        P("위 물품을 이상 없이 인수하였음을 확인합니다."),
    ])


def appointment(s, path):
    rows = [["연번", "현 소속", "직급", "성명", "발령 사항"]]
    for i in range(1, 9):
        rows.append([str(i), _pick(s, ["총무과", "재정과", "행정과"]),
                     _pick(s, ["6급", "7급", "8급"]), s.name(note="성명"),
                     _pick(s, ["전보", "승진", "파견", "복직"])])
    write_hwpx(path, [
        P("인사발령 사항 알림"),
        P("2027. 7. 1. 자 지방공무원 인사발령 사항을 다음과 같이 알립니다."),
        T(rows),
        P(f"문의: 총무과 인사 담당자 {s.name(note='본문 담당자')} "
          f"({s.phone(mobile=False, note='본문')})"),
    ])


def booking(s, path):
    homeroom = _team(s, 2, "담임")
    rows = [["시간", "담임", "학생", "학부모", "상담 방식"]]
    for i in range(8):
        rows.append([f"{14 + i // 2}:{'00' if i % 2 == 0 else '30'}",
                     _rotate(s, homeroom, i, "담임"), s.name(note="학생"), s.name(note="학부모"),
                     _pick(s, ["대면", "전화", "화상"])])
    write_hwpx(path, [P("학부모 상담 예약 현황"), T(rows),
                      P("상담 시간은 사정에 따라 조정할 수 있습니다.")])


def council(s, path):
    members = _team(s, 4, "참석 위원")
    write_hwpx(path, [
        P("제3회 학교운영위원회 회의록"),
        P("참석 위원: " + ", ".join(members)),
        P("안건: 2027학년도 학교회계 예산안 심의"),
        P(f"{s.again(members[0], 'repeat', '발언')} 위원장: 성원이 되었으므로 개회를 선언합니다."),
        P(f"{s.again(members[1], 'repeat', '발언')} 위원: 시설 예산의 산출 근거를 설명해 주십시오."),
        P(f"행정실장 {s.name('body_title', note='직위 뒤')}: 자료를 배부하고 설명드리겠습니다."),
        P(f"{s.again(members[2], 'body_bare', '발언')}: 원안대로 의결하기를 제안합니다."),
        P(f"간사 {s.name(note='간사')}  (서명)"),
    ])


def contest(s, path):
    coaches = _team(s, 3, "코치")
    rows = [["종목", "선수", "코치", "학년"]]
    for i, event in enumerate(["육상", "육상", "수영", "수영", "탁구", "탁구", "유도", "씨름", "양궁",
                               "체조"]):
        rows.append([event, s.name(note="선수"), _rotate(s, coaches, i, "코치"), str(4 + i % 3)])
    write_hwpx(path, [P("교육장배 학생 체육대회 참가 명단"), T(rows),
                      P(f"인솔 책임자: {s.name(note='인솔 책임자')}")])


def evacuation(s, path):
    rows = [["조", "조장", "조원", "집결 장소"]]
    for group, place in enumerate(["운동장", "주차장", "후문 공터", "체육관 앞"], 1):
        members = ", ".join(_team(s, 3, "조원"))
        rows.append([f"{group}조", s.name(note="조장"), members, place])
    write_hwpx(path, [P("화재 대피 훈련 조 편성표"), T(rows),
                      P("경보가 울리면 조장의 안내에 따라 이동합니다.")])


# ───────────────────────── PDF 직접 4종 ─────────────────────────
def circular(s, path):
    page = Page()
    page.line("나래중학교", size=16, gap=30)
    page.line("제목: 여름 방학 중 도서관 개방 안내")
    page.space()
    for text in ("방학 중에도 학생들의 독서 활동을 지원하기 위하여 도서관을 개방합니다.",
                 "개방 기간은 7월 25일부터 8월 14일까지이며 주말은 제외합니다.",
                 "이용 시간은 오전 9시부터 오후 3시까지입니다."):
        page.line(text)
    page.line(f"담당: {s.name(note='담당')}    전화: {s.phone(mobile=False, note='하단')}")
    page.line(f"전자우편: {s.email()}")
    page.line(f"발신 명의 확인자 {s.name(note='확인자')}")
    page.save(path)


def agreement(s, path):
    page = Page()
    page.line("계약 체결 알림", x=220, size=16, gap=40)
    contractor = s.name(note="계약자")
    page.table([["계약 건명", "통학로 안전 시설 설치", "계약 금액", "12,400,000원"],
                ["계약자", contractor, "대리인", s.name(note="대리인")],
                ["연락처", s.phone(), "전자우편", s.email()],
                ["담당 공무원", s.name(note="담당 공무원"), "감독자", s.name(note="감독자")]],
               [80, 200, 70, 165])
    page.line("계약 조건을 확인하시고 착수계를 제출하여 주시기 바랍니다.")
    page.line(f"계약 상대자  {s.again(contractor, 'labeled', '하단')}  귀하")
    page.save(path)


def shuttle(s, path):
    page = Page(height=420)
    page.line("계절학교 셔틀버스 이용 신청", size=14, gap=30)
    columns = [(62, "순"), (90, "신청 아동"), (175, "보호자"), (260, "승차 지점"), (400, "연락처")]
    for x, text in columns:
        page.at(x, page.y, text)
    page.y += 20
    for i in range(1, 27):
        if page.y > 370:
            page._new_page()
        page.at(86 - page.font.text_length(str(i), 10), page.y, str(i))
        page.at(90, page.y, s.name(note="신청 아동"))
        page.at(175, page.y, s.name(note="보호자"))
        page.at(260, page.y, _pick(s, ["시청 정문", "중앙 공원", "터미널 앞", "성당 사거리"]))
        page.at(400, page.y, s.phone())
        page.y += 20
    page.save(path)


def grant(s, path):
    page = Page()
    page.line("장학 증서 수령 확인", x=220, size=16, gap=40)
    rows = [["학년", "수혜 학생", "추천 교사", "장학 부문", "수령"]]
    for i in range(1, 13):
        rows.append([str(1 + i % 3), s.name(note="수혜 학생"), s.name(note="추천 교사"),
                     _pick(s, ["학업 우수", "예체능", "선행 모범"]), "완료"])
    page.table(rows, [50, 120, 120, 140, 60])
    page.line(f"작성자: {s.name(note='작성자')}")
    page.save(path)


# ───────────────────────── 엑셀에서 내보내는 4종 ─────────────────────────
def excel_emergency(s, path):
    rows = [["순", "직", "성함", "휴대전화", "거주지"]]
    for i in range(1, 41):
        rows.append([i, _pick(s, ["교사", "주무관", "실무원"]), s.name(note="성함"), s.phone(),
                     s.address()])
    write_xlsx(path, {"title": "비상연락", "rows": rows})


def excel_proctors(s, path):
    staff = _team(s, 12, "교시")
    rows = [["날짜", "교실", "1교시", "2교시", "3교시"]]
    used = 0
    for i in range(18):
        row = [f"7월 {1 + i // 6}일", f"{1 + i % 3}-{1 + i % 6}"]
        for _ in range(3):
            row.append(_rotate(s, staff, used, "교시"))
            used += 1
        rows.append(row)
    write_xlsx(path, {"title": "감독 배치", "rows": rows})


def excel_helpers(s, path):
    rows = [["번호", "도우미", "지급 계좌", "금액"]]
    for i in range(1, 17):
        rows.append([i, s.name(note="도우미"), s.account(), 90000])
    write_xlsx(path, {"title": "수당", "rows": rows})


def excel_classes(s, path):
    rows = [["번호", "강좌", "학년", "수강생", "보호자 연락처"]]
    for i in range(1, 31):
        rows.append([i, _pick(s, ["바둑", "댄스", "코딩", "수채화", "축구"]), 1 + i % 6,
                     s.name(note="수강생"), s.phone()])
    write_xlsx(path, {"title": "수강 명단", "rows": rows})


FORMS = (
    [food_check, course_log, kindergarten, service_hours, takeout, clubs, expenses, night_shift],
    [transfer, pledge, delivery, appointment, booking, council, contest, evacuation],
    [circular, agreement, shuttle, grant],
    [excel_emergency, excel_proctors, excel_helpers, excel_classes],
)
SEED = 90210

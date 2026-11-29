"""PDF 서식 12종 (가상 데이터): 직접 그린 8종 + 실제 엑셀에서 내보낸 4종."""
from evaluation.writers import Page, write_xlsx


def official(s, path):
    page = Page()
    page.line("충청북도교육청", size=16, gap=30)
    page.line("수신  수신자 참조")
    page.line("제목  2026년 우수 공무원 표창 대상자 추천 알림")
    page.space()
    page.line("1. 관련: 총무과-5678(2026. 11. 5.)")
    page.line(f"2. 표창 대상자로 {s.name('body_title', note='본문')} 주무관을 추천합니다.")
    page.line(f"3. 공적 조서는 {s.name('body_bare', note='본문')}에게 제출하여 주시기 바랍니다.")
    page.space(200)
    page.line(f"주무관 {s.name(note='결재란')}    팀장 {s.name(note='결재란')}    "
              "과장 전결")
    page.line(f"전화 {s.phone(mobile=False)}  /  전자우편 {s.email()}")
    page.save(path)


def application(s, path):
    page = Page()
    page.line("방과후학교 수강료 지원 신청서", x=180, size=15, gap=30)
    student, parent = s.name(), s.name()
    page.table([["학생 성명", student, "생년월일", s.birth("dots", young=True)],
                ["보호자 성명", parent, "휴대전화", s.phone()],
                ["이메일", s.email(), "관계", "부"]], [80, 175, 70, 190])
    page.table([["주소", s.address()]], [80, 435])
    page.table([["은행", "농협", "계좌번호", s.account()],
                ["예금주", s.again(parent, "labeled"), "비고", ""]], [80, 175, 70, 190])
    page.line(f"위와 같이 신청합니다.      신청인  {s.again(parent, 'labeled')}  (인)")
    page.save(path)


def roster_bordered(s, path):
    page = Page()
    page.line("2026년 연수 이수 현황", size=14, gap=26)
    rows = [["연번", "성명", "생년월일", "연락처", "주민등록번호", "이수"]]
    for i in range(1, 21):
        rows.append([str(i), s.name(), s.birth("iso"), s.phone(), s.rrn(), "완료"])
    page.table(rows, [35, 100, 80, 120, 120, 50])
    page.save(path)


def roster_borderless(s, path):
    page = Page()
    page.line("방학 중 돌봄교실 신청 명단", size=14, gap=30)
    columns = [50, 90, 190, 290, 420]
    for x, text in zip(columns, ["번호", "학생명", "생년월일", "보호자 연락처", "담임"]):
        page.at(x, page.y, text)
    page.y += 20
    for i in range(1, 19):
        values = [str(i), s.name(), s.birth("dots", young=True), s.phone(),
                  s.name(note="담임 열")]
        for x, text in zip(columns, values):
            page.at(x, page.y, text)
        page.y += 20
    page.space()
    page.line("※ 신청 순서대로 작성하였습니다.", x=50)
    page.save(path)


def confirmation(s, path):
    page = Page()
    page.line("사 실 확 인 서", x=240, size=16, gap=40)
    person = s.name()
    page.line(f"성명: {person}      생년월일: {s.birth('korean')}")
    page.line(f"주소: {s.address()}")
    page.line(f"연락처: {s.phone()}      이메일: {s.email()}")
    page.space(30)
    page.line(f"본인 {s.again(person, 'body_bare', '확인 문장')}은 2026년 11월 3일 발생한 "
              "시설물 파손 상황을")
    page.line(f"목격하였으며, 함께 있던 {s.name('body_title', note='본문')} 교사에게 "
              "알렸음을 확인합니다.")
    page.space(60)
    page.line(f"확인자:  {s.again(person, 'labeled')}   (서명)", x=300)
    page.save(path)


def certificate(s, path):
    page = Page()
    page.line("재 직 증 명 서", x=230, size=18, gap=50)
    holder = s.name(spaced=True, note="증명서 성명")
    page.line(f"성      명 :  {holder}")
    page.line(f"주민등록번호 :  {s.rrn()}")
    page.line(f"주      소 :  {s.address()}")
    page.line("소      속 :  다온중학교")
    page.line("직      급 :  지방교육행정주사보")
    page.line("재 직 기 간 :  2015. 3. 1. ~ 현재")
    page.space(40)
    page.line("위와 같이 재직하고 있음을 증명합니다.", x=180)
    page.line("2026년 11월 29일", x=230)
    page.line("다 온 중 학 교 장", x=220, size=14)
    page.save(path)


def notice(s, path):
    page = Page()
    page.line("학부모 상담 주간 안내", size=15, gap=30)
    page.line("학부모님의 가정에 평안이 깃들기를 바랍니다.")
    page.line(f"1학년은 {s.name('body_title', note='학년 담당')} 선생님, "
              f"2학년은 {s.name('body_title', note='학년 담당')} 선생님께 신청해 주십시오.")
    page.line(f"상담실 담당은 {s.name('body_bare', note='본문')}이며 연락처는 "
              f"{s.phone(note='본문')}입니다.")
    page.line(f"전자 신청: {s.email()}")
    page.line(f"교감 {s.name('body_title', note='직함 앞')} / "
              f"교무부장 {s.name('body_title', note='직함 앞')}")
    page.save(path)


def payment(s, path):
    page = Page()
    page.line("여비 지급 청구서", size=15, gap=30)
    rows = [["성명", "직급", "은행", "계좌번호", "금액"]]
    for _ in range(10):
        rows.append([s.name(), "주무관", "농협", s.account(), "25,000원"])
    page.table(rows, [100, 70, 60, 175, 100])
    page.line(f"청구인 대표: {s.name()}    연락처: {s.phone()}")
    page.save(path)


# ───────────── 엑셀에서 내보내는 서식 ─────────────
def excel_contacts(s, path):
    rows = [["연번", "소속", "성명", "휴대전화", "이메일"]]
    for i in range(1, 31):
        rows.append([i, "행정실", s.name(), s.phone(), s.email()])
    write_xlsx(path, {"title": "연락처", "rows": rows})


def excel_students(s, path):
    rows = [["번호", "학생명", "생년월일", "보호자명", "연락처", "주소"]]
    for i in range(1, 26):
        rows.append([i, s.name(), s.birth_date(young=True), s.name(), s.phone(), s.address()])
    write_xlsx(path, {"title": "학생", "rows": rows})


def excel_accounts(s, path):
    rows = [["순", "성명", "주민등록번호", "은행명", "계좌번호", "금액"]]
    for i in range(1, 21):
        rows.append([i, s.name(), s.rrn(), "농협", s.account(), 50000])
    write_xlsx(path, {"title": "지급", "rows": rows})


def excel_application(s, path):
    holder = s.name()
    rows = [["연수 신청서", "", "", ""],
            ["성 명", holder, "생년월일", s.birth("iso")],
            ["연락처", s.phone(), "전자우편", s.email()],
            ["주 소", s.address(), "", ""],
            [f"신청자 {s.again(holder, 'labeled')} (인)", "", "", ""]]
    write_xlsx(path, {"title": "신청서", "rows": rows, "merge": ["A1:D1", "B4:D4", "A5:D5"]})


DRAWN = [official, application, roster_bordered, roster_borderless, confirmation, certificate,
         notice, payment]
EXPORTED = [excel_contacts, excel_students, excel_accounts, excel_application]

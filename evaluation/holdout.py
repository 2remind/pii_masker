"""검증용 새 서식 24종. 프로그램 수정을 마친 뒤에 만들었고, 이 결과를 보고는 고치지 않습니다."""
from evaluation.writers import Page, P, T, write_hwpx, write_xlsx


def _pick(s, values):
    return s.people.random.choice(values)


# ───────────────────────── 엑셀 8종 ─────────────────────────
def instructors(s, path):
    rows = [["2027학년도 방과후학교 강사 현황"], [],
            ["연번", "프로그램", "강사명", "연락처", "계약 기간", "수당 입금 계좌"]]
    for i in range(1, 13):
        rows.append([i, _pick(s, ["로봇 과학", "바이올린", "창의 수학", "생활 체육", "한자 급수"]),
                     s.name(note="강사명"), s.phone(), "2027.3.~2027.12.", s.account()])
    rows.append(["※ 계약 기간 중 변동 사항이 있으면 즉시 알려 주시기 바랍니다."])
    write_xlsx(path, {"title": "강사 현황", "rows": rows, "merge": ["A1:F1"]})


def bus(s, path):
    rows = [["노선", "정류장", "학생 성명", "학년", "보호자", "비상 연락", "탑승 지도"]]
    helper = [s.name(note="탑승 지도") for _ in range(3)]
    for i in range(1, 19):
        who = helper[i % 3]
        if i > 3:
            who = s.again(who, "labeled", "탑승 지도")
        rows.append([f"{1 + i % 3}호차", _pick(s, ["시청 앞", "중앙시장", "은행나무길", "우체국 앞"]),
                     s.name(note="학생 성명"), 1 + i % 6, s.name(note="보호자"), s.phone(), who])
    write_xlsx(path, {"title": "통학버스", "rows": rows})


def inspection(s, path):
    rows = [["시설 안전 점검 일지"],
            ["점검일", "점검 장소", "점검 결과", "점검자", "조치 내용", "확인"]]
    for i in range(1, 15):
        rows.append([f"2027-01-{i:02d}", _pick(s, ["급식실", "과학실", "체육관", "옥상", "보일러실"]),
                     _pick(s, ["양호", "보수 필요", "주의"]), s.name(note="점검자"),
                     _pick(s, ["이상 없음", "전구 교체 완료", "안전 표지 부착 예정", "업체 방문 요청"]),
                     s.name(note="확인")])
    write_xlsx(path, {"title": "점검", "rows": rows, "merge": ["A1:F1"]})


def library(s, path):
    rows = [["대출일", "도서명", "대출자", "반납 예정일", "반납 여부"]]
    books = ["나무를 심은 사람", "어린 왕자", "정원의 하루", "한국사 이야기", "우주의 신비", "마당을 나온 암탉"]
    for i in range(1, 21):
        rows.append([f"2027-03-{i:02d}", _pick(s, books), s.name(note="대출자"),
                     f"2027-04-{i:02d}", _pick(s, ["반납", "연체", "대출 중"])])
    write_xlsx(path, {"title": "대출 대장", "rows": rows})


def budget(s, path):
    rows = [["일자", "적요", "금액", "거래처", "대표자", "담당"]]
    for i in range(1, 16):
        rows.append([f"2027-02-{i:02d}",
                     _pick(s, ["교수학습 자료 구입", "시설 유지 보수", "연수 운영비", "급식 기구 수리"]),
                     150000 + i * 7000, _pick(s, ["가온상사", "나래기획", "다온시스템", "새솔문구"]),
                     s.name(note="대표자"), s.name(note="담당")])
    rows.append(["합계", "", 3090000, "", "", ""])
    write_xlsx(path, {"title": "집행 내역", "rows": rows,
                      "header": f"출력: {s.name(note='머리글 출력자')}"})


def freshmen(s, path):
    rows = [["접수번호", "성명", "성별", "생년월일", "출신학교", "주소", "보호자(관계)", "보호자 연락처"]]
    for i in range(1, 16):
        rows.append([f"27-{i:03d}", s.name(), _pick(s, ["남", "여"]), s.birth_date(young=True),
                     _pick(s, ["가온초", "나래초", "다온초"]), s.address(),
                     s.name(note="보호자(관계)"), s.phone()])
    write_xlsx(path, {"title": "배정 명단", "rows": rows})


def staff(s, path):
    rows = [["2027. 1. 1. 기준 직원 현황"],
            ["부서", "직급", "성 명", "발령일", "휴대전화", "내선", "주소", "비상 연락 가족"]]
    for i in range(1, 15):
        rows.append([_pick(s, ["총무과", "재정과", "시설과"]), _pick(s, ["6급", "7급", "8급", "9급"]),
                     s.name(), "2025-07-01", s.phone(), 200 + i, s.address(),
                     s.name(note="비상 연락 가족")])
    write_xlsx(path, {"title": "직원 현황", "rows": rows, "merge": ["A1:H1"]})


def volunteers(s, path):
    rows = [["학년 반", "자녀명", "봉사자", "연락처", "희망 요일", "참고 사항"]]
    for i in range(1, 17):
        note = "오전만 가능" if i % 3 else "작년에도 참여함"
        rows.append([f"{1 + i % 6}-{1 + i % 4}", s.name(note="자녀명"), s.name(note="봉사자"),
                     s.phone(), _pick(s, ["월", "화", "수", "목", "금"]), note])
    rows.append([f"※ 문의: {s.name('body_title', note='안내 문장')} 교사"])
    write_xlsx(path, {"title": "봉사 신청", "rows": rows})


# ───────────────────────── 한글 8종 ─────────────────────────
def field_trip(s, path):
    student, parent = s.name(), s.name()
    write_hwpx(path, [
        P("현장체험학습 참가 동의서"),
        P("본교에서는 교육과정과 연계하여 다음과 같이 체험학습을 운영하고자 합니다."),
        P("일시: 2027. 5. 14.(금) 09:00~15:00    장소: 국립청주박물관"),
        T([["학년 반", "3학년 2반", "학생 이름", student],
           ["보호자 성함", parent, "연락처", s.phone()],
           ["특이 사항", ("차멀미가 있음", 3, 1)]]),
        P(f"지도교사 {s.name(note='지도교사')}    인솔 책임 {s.name(note='인솔 책임')}"),
        P(f"위 학생 {s.again(student, 'repeat', '동의 문장')}의 참가에 동의합니다."),
        P(f"보호자 : {s.again(parent, 'labeled', '서명란')} (서명 또는 인)"),
    ])


def lost_item(s, path):
    reporter = s.name(note="신고인")
    write_hwpx(path, [
        P("분실물 습득 신고서"),
        T([["신고인", reporter, "연락처", s.phone()],
           ["습득자", s.name(note="습득자"), "습득 장소", "본관 2층 복도"],
           ["물품", "검은색 필통", "습득 일시", "2027. 4. 2."],
           ["인계 받은 사람", s.name(note="인계 받은 사람"), "보관 장소", "교무실"]]),
        P("습득한 물품은 6개월간 보관한 뒤 규정에 따라 처리합니다."),
        P(f"신고인 {s.again(reporter, 'labeled', '서명란')} (인)"),
    ])


def handover(s, path):
    giver, taker = s.name(note="인계자"), s.name(note="인수자")
    write_hwpx(path, [
        P("업무 인계·인수서"),
        P("1. 인계 업무: 급여, 연말정산, 사회보험 업무 전반"),
        P("2. 미결 사항: 11월분 초과근무수당 정산, 퇴직 적립금 확인"),
        P("3. 참고 자료: 업무 편람, 전년도 결산 자료"),
        P(f"인계자 : 직 주무관   성명 {giver}  (인)"),
        P(f"인수자 : 직 주무관   성명 {taker}  (인)"),
        P(f"입회자 : 직 팀장     성명 {s.name(note='입회자')}  (인)"),
        P(f"{s.again(giver, 'repeat', '말미')} 주무관의 잔여 업무는 "
          f"{s.again(taker, 'repeat', '말미')} 주무관이 처리한다."),
    ])


def dispatch(s, path):
    write_hwpx(path, [
        P("충청북도교육청"),
        P("수신  각급 학교장"),
        P("제목  2027년 정보보호 교육 실시 안내"),
        P("1. 관련: 개인정보 보호법 제28조 및 총무과-120(2027. 1. 5.)"),
        P("2. 각 기관에서는 연 1회 이상 정보보호 교육을 실시하고 그 결과를 제출해 주시기 바랍니다."),
        P("  가. 교육 대상: 전 교직원      나. 교육 방법: 집합 또는 원격"),
        P("  다. 제출 기한: 2027. 11. 30.까지"),
        P(f"3. 기타 자세한 사항은 {s.name('body_title', note='본문')} 장학사에게 문의하시기 바랍니다."),
        P("붙임  교육 자료 1부.  끝."),
        T([["주무관", s.name(note="결재란"), "사무관", s.name(note="결재란"), "과장",
            s.name(note="결재란")]]),
        P(f"협조자 {s.name(note='협조자')}"),
    ], footer=(f"우 28000 충청북도 청주시 서원구 청남로 000 / 전화 {s.phone(mobile=False)}"
               f" / {s.email()} / 비공개"))
    s.public("청주시 서원구 청남로 000")


def award_record(s, path):
    person = s.name(note="공적조서 성명")
    write_hwpx(path, [
        P("공  적  조  서"),
        T([["소 속", "가온중학교", "직 급", "지방교육행정주사"],
           ["성    명", person, "생년월일", s.birth("dots")],
           ["주 소", (s.address(), 3, 1)],
           ["공적 요지", ([P("예산의 효율적 집행과 시설 개선에 기여함."),
                        P(f"위 {s.again(person, 'repeat', '공적 요지')}은 성실한 자세로 "
                          "동료의 모범이 됨.")], 3, 1)]]),
        P(f"추천자  직위: 교장   성명: {s.name(note='추천자')}"),
        P(f"조사자  직위: 행정실장   성명: {s.name(note='조사자')}"),
    ])


def allergy(s, path):
    rows = [["번호", "학생 성명", "알레르기 식품", "보호자", "보호자 전화"]]
    for i in range(1, 11):
        rows.append([str(i), s.name(note="학생 성명"),
                     _pick(s, ["우유", "달걀", "땅콩", "새우", "해당 없음", "복숭아"]),
                     s.name(note="보호자"), s.phone()])
    write_hwpx(path, [
        P("학교급식 알레르기 조사 결과"),
        T(rows),
        P("해당 식품이 포함된 날에는 대체 식단을 제공합니다."),
        P(f"영양교사 {s.name(note='영양교사')}  /  보건교사 {s.name(note='보건교사')}"),
    ])


def meeting_report(s, path):
    head, vice = s.name(note="참석 목록"), s.name(note="참석 목록")
    teacher = s.name(note="참석 목록")
    write_hwpx(path, [
        P("교직원 회의 결과 보고"),
        P("일시: 2027. 3. 5. 15:30   장소: 시청각실"),
        P(f"참석: 교장 {head}, 교감 {vice}, 교사 {teacher} 외 20명"),
        P("안건 1. 학사 일정 조정  안건 2. 안전 교육 계획"),
        P(f"{s.again(vice, 'repeat', '발언')} 교감: 일정 조정안을 설명드리겠습니다."),
        P(f"{s.again(teacher, 'body_bare', '발언')}: 학년별 의견을 먼저 들어 주십시오."),
        P(f"{s.again(head, 'repeat', '발언')} 교장: 다음 회의에서 확정합시다."),
        P(f"기록자 {s.name(note='기록자')}"),
    ])


def prizes(s, path):
    rows = [["번호", "상 이름", "수상자", "학년 반", "비고"]]
    for i in range(1, 13):
        rows.append([f"제{i}호", _pick(s, ["표창장", "우수상", "장려상", "봉사상", "개근상"]),
                     s.name(note="수상자"), f"{1 + i % 3}-{1 + i % 5}", ""])
    write_hwpx(path, [P("2027학년도 상장 발급 대장"), T(rows),
                      P("상장은 졸업식 및 종업식에서 수여함.")])


# ───────────────────────── PDF 직접 4종 ─────────────────────────
def announcement(s, path):
    page = Page()
    page.line("2027년 상반기 평생교육 수강생 모집 공고", size=15, gap=30)
    for text in ("지역 주민의 평생학습 기회를 넓히기 위하여 다음과 같이 수강생을 모집합니다.",
                 "1. 모집 기간: 2027. 2. 1.부터 2. 19.까지",
                 "2. 모집 과정: 서예, 도자기 공예, 정보화 기초, 생활 영어",
                 "3. 신청 방법: 방문 또는 전자우편 접수",
                 "4. 유의 사항: 정원을 초과하면 추첨으로 선정하며 개별 통지합니다.",
                 "5. 수강료는 무료이며 재료비는 본인이 부담합니다."):
        page.line(text)
    page.line(f"접수처: {s.email()}")
    page.line(f"문의: 학생지원과 {s.name('body_bare', note='문의처')} "
              f"({s.phone(mobile=False, note='문의처')})")
    page.space(30)
    page.line("충청북도○○교육지원청교육장", x=200, size=13)
    page.save(path)


def receipt(s, path):
    page = Page()
    page.line("민원 서류 접수증", x=220, size=16, gap=40)
    applicant = s.name(note="신청자")
    page.table([["접수번호", "2027-0412", "접수일", "2027. 4. 12."],
                ["신청자", applicant, "연락처", s.phone()],
                ["민원 종류", "교육비 납입 증명", "처리 기한", "3일"],
                ["접수자", s.name(note="접수자"), "발급 담당", s.name(note="발급 담당")]],
               [90, 170, 80, 160])
    page.line("접수증을 지참하시면 서류를 찾아가실 수 있습니다.")
    page.line(f"수령인  {s.again(applicant, 'labeled', '수령란')}  (서명)")
    page.save(path)


def participants(s, path):
    page = Page(height=420)
    page.line("겨울 캠프 참여 학생 명단", size=14, gap=30)
    columns = [(62, "순"), (90, "참여 학생"), (190, "생년월일"), (290, "보호자 연락처"),
               (420, "인솔 교사")]
    for x, text in columns:
        page.at(x, page.y, text)
    page.y += 20
    for i in range(1, 29):
        if page.y > 370:
            page._new_page()
        width = page.font.text_length(str(i), 10)
        page.at(86 - width, page.y, str(i))
        page.at(90, page.y, s.name(note="참여 학생"))
        page.at(190, page.y, s.birth("dots", young=True))
        page.at(290, page.y, s.phone())
        page.at(420, page.y, s.name(note="인솔 교사"))
        page.y += 20
    page.save(path)


def proxy(s, path):
    page = Page()
    page.line("위  임  장", x=250, size=18, gap=50)
    giver, agent = s.name(note="위임인"), s.name(note="수임인")
    page.line("위 임 인    (본인)")
    page.line(f"    성      명 :  {giver}")
    page.line(f"    생 년 월 일 :  {s.birth('korean')}")
    page.line(f"    주      소 :  {s.address()}")
    page.space()
    page.line("수 임 인    (대리인)")
    page.line(f"    성      명 :  {agent}")
    page.line(f"    주민등록번호 :  {s.rrn()}")
    page.line(f"    전 화 번 호 :  {s.phone()}")
    page.space()
    page.line("위 임 인은 수임인에게 졸업 증명서 발급 신청에 관한 권한을 위임합니다.")
    page.space(40)
    page.line(f"위임인  {s.again(giver, 'labeled', '서명란')}  (인)", x=320)
    page.save(path)


# ───────────────────────── 엑셀에서 내보내는 4종 ─────────────────────────
def excel_staff(s, path):
    rows = [["순", "부서", "직위", "이름", "휴대폰", "비고"]]
    for i in range(1, 46):
        rows.append([i, _pick(s, ["교무실", "행정실", "급식실"]), _pick(s, ["교사", "주무관", "실무원"]),
                     s.name(), s.phone(), ""])
    write_xlsx(path, {"title": "연락망", "rows": rows})


def excel_awards(s, path):
    rows = [["번호", "학년", "반", "이름", "생년월일", "수상 내역"]]
    for i in range(1, 26):
        rows.append([i, 1 + i % 3, 1 + i % 6, s.name(), s.birth_date(young=True),
                     _pick(s, ["과학 탐구 대회 우수", "백일장 장려", "체육 대회 최우수"])])
    write_xlsx(path, {"title": "수상자", "rows": rows})


def excel_fees(s, path):
    rows = [["연번", "강사", "주민번호", "은행", "계좌번호", "지급액"]]
    for i in range(1, 16):
        rows.append([i, s.name(note="강사"), s.rrn(), _pick(s, ["농협", "국민", "신한"]),
                     s.account(), 80000 + i * 1000])
    write_xlsx(path, {"title": "강사료", "rows": rows})


def excel_counsel(s, path):
    rows = [["접수일", "학생", "학부모", "연락처", "상담 교사", "상담 주제"]]
    for i in range(1, 21):
        rows.append([f"2027-03-{i:02d}", s.name(note="학생"), s.name(note="학부모"), s.phone(),
                     s.name(note="상담 교사"), _pick(s, ["진로", "교우 관계", "학습 방법", "생활 습관"])])
    write_xlsx(path, {"title": "상담 신청", "rows": rows})


FORMS = (
    [instructors, bus, inspection, library, budget, freshmen, staff, volunteers],
    [field_trip, lost_item, handover, dispatch, award_record, allergy, meeting_report, prizes],
    [announcement, receipt, participants, proxy],
    [excel_staff, excel_awards, excel_fees, excel_counsel],
)
SEED = 51500

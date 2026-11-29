"""한글 서식 12종 (가상 데이터)."""
from evaluation.writers import P, T, write_hwpx


def _split(value):
    """서식 때문에 이름이 두 run 으로 나뉜 모양."""
    return value[:1], value[1:]


def participation(s, path):
    student, parent = s.name(), s.name()
    write_hwpx(path, [
        P("교육활동 참가 신청서"),
        T([["성 명", student, "생년월일", s.birth(young=True)],
           ["학 교", "가온초등학교", "학년 반", "4학년 2반"],
           ["주 소", (s.address(), 3, 1)],
           ["보호자 성명", parent, "보호자 연락처", s.phone()],
           ["전자우편", (s.email(), 3, 1)]]),
        P("위 학생 ", *_split(s.again(student)), "의 참가를 신청합니다."),
        P("2026년 11월 20일"),
        P("신청인(보호자): ", s.again(parent, "labeled"), " (서명)"),
    ])


def consent(s, path):
    student, parent = s.name(), s.name()
    write_hwpx(path, [
        P("개인정보 수집·이용 동의서"),
        P("가온중학교는 아래와 같이 개인정보를 수집·이용합니다."),
        P("1. 수집 항목: 성명, 생년월일, 주소, 연락처"),
        P("2. 보유 기간: 졸업 후 3년"),
        P(f"학생 성명: {student}    생년월일: {s.birth('loose', young=True)}"),
        P(f"주소: {s.address()}"),
        P(f"보호자 성명 : {parent}    (인)    연락처 : {s.phone()}"),
        P("2026.    .    ."),
        P("가온중학교장 귀하"),
    ])


def official(s, path):
    officer = s.name(note="기안문 담당")
    manager = s.name("body_bare", note="결재란 팀장 이름")
    write_hwpx(path, [
        P("충청북도○○교육지원청"),
        P("수신  각급 학교장"),
        P("제목  2026년 지방공무원 직무연수 대상자 알림"),
        P("1. 관련: 총무과-1234(2026. 11. 2.)"),
        P(f"2. 위 호와 관련하여 {s.name('body_title', note='본문')} 주무관 외 2명을 "
          "연수 대상자로 선정하였음을 알립니다."),
        P(f"3. 대상자: {s.name()}, {s.name()}"),
        P("붙임  연수 일정 1부.  끝."),
        T([["주무관", officer, "팀장", manager]]),
        P(f"협조자 {s.name('body_bare', note='협조자')}"),
    ], footer=(f"우 28000  충청북도 청주시 서원구 청남로 000  /  전화 {s.phone(mobile=False)}"
               f"  /  전자우편 {s.email()}"))
    s.public("청주시 서원구 청남로 000")


def newsletter(s, path):
    teacher = s.name("body_title", note="인사말 교사")
    write_hwpx(path, [
        P("가 정 통 신 문"),
        P("학부모님 안녕하십니까? 가정에 건강과 행복이 가득하시기를 바랍니다."),
        P(f"올해 3학년 1반은 {teacher} 선생님이 담임을 맡습니다."),
        P(f"방과후학교는 {s.name('body_title', note='본문')} 강사님이 지도하며 "
          f"문의는 {s.phone(note='본문')}로 해 주시기 바랍니다."),
        P(f"학부모회장 {s.name('body_title', note='직함 뒤')}님의 후원에 감사드립니다."),
        P(f"담임교사: {s.name(note='라벨')}   보건교사 {s.name(note='직함 라벨')}"),
        P(f"전자우편 {s.email()}"),
    ], header="가온초등학교")


def counsel(s, path):
    student = s.name()
    friend = s.name("body_bare", note="상담 내용 속 친구")
    write_hwpx(path, [
        P("학생 상담 일지"),
        T([["학생명", student, "상담일", "2026. 11. 10."],
           ["상담자", s.name(note="상담자 칸"), "상담 방법", "대면"],
           ["상담 내용", ([P(f"{s.again(student)} 학생은 최근 {friend}와 다툼이 있었다고 말함."),
                        P(f"어머니 {s.name('body_title', note='가족 호칭 뒤')}씨와 통화함"
                          f"({s.phone(note='상담 내용')})."),
                        P(f"{s.again(friend, 'body_bare', '상담 내용 반복')}에게도 "
                          "상담을 권하기로 함.")], 3, 1)]]),
    ])


def personnel(s, path):
    holder = s.name()
    write_hwpx(path, [
        P("인 사 기 록 카 드"),
        T([[("사진", 1, 3), "성 명", holder, "주민등록번호", s.rrn()],
           ["생년월일", s.birth("korean"), "휴대전화", s.phone()],
           ["주 소", (s.address(), 3, 1)],
           [("가족사항", 1, 4), "관계", "성명", "생년월일", "연락처"],
           ["배우자", s.name(), s.birth("dots"), s.phone()],
           ["자", s.name(), s.birth("dots", young=True), ""],
           ["모", s.name(), s.birth("dots"), s.phone()]]),
        P("위 기재 사항은 사실과 다름이 없습니다."),
        P(f"작성자  {s.again(holder, 'labeled')}  (인)"),
    ])


def resume(s, path):
    holder = s.name()
    write_hwpx(path, [
        P("이  력  서"),
        T([["이름", holder, "영문 이름", s.name(variant="foreign", note="영문 이름 칸")],
           ["생년월일", s.birth("apostrophe"), "H.P", s.phone()],
           ["E-mail", (s.email(), 3, 1)],
           ["현 거주지", (s.address(), 3, 1)]]),
        T([["기간", "근무처", "직위", "담당업무"],
           ["2018.3.~2020.2.", "나래초등학교", "교사", "담임"],
           ["2020.3.~2026.2.", "다온초등학교", "교사", "정보"]]),
        P("추천인"),
        T([["성명", "관계", "연락처"], [s.name(), "전 직장 상사", s.phone()],
           [s.name(), "대학 교수", s.phone()]]),
    ])


def minutes(s, path):
    members = [s.name(note="참석자 목록") for _ in range(5)]
    chair = members[0]
    write_hwpx(path, [
        P("학교급식소위원회 회의록"),
        P("일시: 2026. 11. 12.(목) 15:00    장소: 회의실"),
        P("참석자: " + ", ".join(members)),
        P(f"위원장 {s.again(chair)}: 지금부터 회의를 시작하겠습니다."),
        P(f"{s.again(members[1], 'body_bare', '발언자')}: 식재료 업체 선정 기준을 확인해야 합니다."),
        P(f"{s.again(members[2])} 위원: 지난달 검수 결과를 공유해 주십시오."),
        P(f"영양교사 {s.name('body_title', note='직함 뒤')}: 검수 결과는 양호합니다."),
        P(f"간사 {s.name('body_title', note='직함 뒤')}가 회의록을 작성함."),
    ])


def commission(s, path):
    rows = [["연번", "위원 성명", "소속", "직위", "연락처", "계좌번호"]]
    for i in range(1, 9):
        rows.append([str(i), s.name(), "나래대학교", "교수", s.phone(), s.account()])
    person = s.name()
    write_hwpx(path, [
        P("평가위원 위촉 명단 및 동의서"),
        T(rows),
        P(f"본인은 평가위원 위촉에 동의합니다.  성명: {person}  (서명)"),
        P(f"주민등록번호: {s.rrn()}"),
        P(f"수당 입금 계좌: 농협 {s.account()} (예금주 {s.again(person, 'labeled')})"),
    ])


def trip(s, path):
    traveller = s.name(note="출장자 칸")
    write_hwpx(path, [
        P("출 장 신 청 서"),
        T([["소속", "총무과", "직급", "주무관"],
           ["출장자", traveller, "비상연락", s.phone()],
           ["동행자", (s.name(note="동행자 칸"), 3, 1)],
           ["출장지", ("세종특별자치시 교육부", 3, 1)],
           ["출장 목적", (f"{s.again(traveller)} 주무관 외 1명 정책 협의 참석", 3, 1)],
           ["차량번호", ("관용차 이용", 3, 1)]]),
        P("위와 같이 출장을 신청합니다."),
    ])
    s.public("세종특별자치시 교육부")


def contract(s, path):
    party = s.name("body_bare", note="계약 전문")
    write_hwpx(path, [
        P("시간제 강사 채용 계약서"),
        P(f"가온고등학교장(이하 '갑')과 {party}(이하 '을')은 다음과 같이 계약한다."),
        P("제1조(계약 기간) 2026. 3. 1.부터 2026. 12. 31.까지로 한다."),
        P("제2조(보수) 시간당 25,000원을 지급한다."),
        P("(갑) 가온고등학교장 (직인)"),
        P(f"(을) 성    명: {s.again(party, 'labeled')}"),
        P(f"     주민등록번호: {s.rrn()}"),
        P(f"     주       소: {s.address()}"),
        P(f"     연  락  처: {s.phone()}"),
        P(f"     급여 계좌: {s.account()}"),
    ])


def phone_tree(s, path):
    rows = [["직위", "성명", "휴대전화", "직위", "성명", "휴대전화"]]
    for _ in range(7):
        rows.append(["교사", s.name(), s.phone(), "직원", s.name(), s.phone()])
    write_hwpx(path, [
        P("비상 연락 체계"),
        T([["교장", s.name(note="상단 연락 칸"), s.phone()],
           ["교감", s.name(note="상단 연락 칸"), s.phone()]]),
        T(rows),
        P(f"야간 연락: 당직 {s.name('body_title', note='본문')} 실무원 {s.phone(note='본문')}"),
    ], note=f"작성 문의: {s.name('body_title', note='각주')} 주무관")


FORMS = [participation, consent, official, newsletter, counsel, personnel, resume, minutes,
         commission, trip, contract, phone_tree]

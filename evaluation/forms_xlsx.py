"""엑셀 서식 12종 (가상 데이터). s: plant.Sheet, path: 저장 경로"""
from evaluation.writers import write_xlsx

DEPTS = ["총무과", "행정과", "재정과", "시설과", "교육과", "학생지원과"]
RANKS = ["주무관", "팀장", "장학사", "교사", "실무원"]


def _pick(s, values):
    return s.people.random.choice(values)


def contacts(s, path):
    rows = [["2026년 부서별 비상연락망"], [],
            ["연번", "부서", "직급", "성명", "휴대전화", "사무실", "비고"]]
    office = s.public("043-000-1000")
    for i in range(1, 26):
        rows.append([i, _pick(s, DEPTS), _pick(s, RANKS), s.name(), s.phone(), office, ""])
    write_xlsx(path, {"title": "비상연락망", "rows": rows, "merge": ["A1:G1"]})


def students(s, path):
    rows = [["학년", "반", "번호", "학생명", "생년월일", "보호자 성명", "보호자 연락처", "주소"]]
    for i in range(1, 21):
        rows.append([3, 1 + i % 3, i, s.name(), s.birth_date(young=True), s.name(), s.phone(),
                     s.address()])
    write_xlsx(path, {"title": "3학년 학적", "rows": rows})


def payroll(s, path):
    rows = [["2026년 11월 강사수당 지급 명세"],
            ["순", "성명", "주민등록번호", "은행명", "계좌번호", "지급액", "비고"]]
    for i in range(1, 16):
        rows.append([i, s.name(), s.rrn(), _pick(s, ["농협", "국민", "신한", "우리"]),
                     s.account(), 120000 + i * 5000, ""])
    rows.append(["합계", "", "", "", "", 2400000, ""])
    write_xlsx(path, {"title": "지급명세", "rows": rows, "merge": ["A1:G1"]})


def training(s, path):
    rows = [["순번", "소속", "직급", "성 명", "생년월일", "연락처", "이메일", "신청 과정"]]
    for i in range(1, 21):
        rows.append([i, _pick(s, ["가온초", "나래중", "다온고", "교육지원청"]), _pick(s, RANKS),
                     s.name(), s.birth(_pick(s, ["six", "short", "dots", "iso"])), s.phone(),
                     s.email(), "회계 실무"])
    write_xlsx(path, {"title": "연수 신청", "rows": rows})


def personnel_card(s, path):
    holder = s.name(note="인사기록카드 성명")
    rows = [
        ["인 사 기 록 카 드"],
        ["성명(한글)", holder, "", "주민등록번호", s.rrn(), ""],
        ["생년월일", s.birth("korean"), "", "휴대전화", s.phone(), ""],
        ["전자우편", s.email(), "", "자택전화", s.phone(mobile=False), ""],
        ["현주소", s.address(), "", "", "", ""],
        ["등록기준지", s.address(), "", "", "", ""],
        ["가족사항"],
        ["관계", "성명", "생년월일", "직업", "동거여부", "연락처"],
        ["배우자", s.name(), s.birth("dots"), "회사원", "동거", s.phone()],
        ["자", s.name(), s.birth("dots", young=True), "학생", "동거", ""],
        ["부", s.name(), s.birth("dots"), "무직", "비동거", s.phone()],
        ["임용사항"],
        ["임용일자", "발령사항", "", "", "발령청", ""],
        ["2015.03.01.", "신규임용", "", "", "충청북도교육감", ""],
        ["2020.09.01.", "전보", "", "", "충청북도교육감", ""],
    ]
    rows.append(["확인", f"위 기록은 {holder} 본인이 확인함", "", "", "", ""])
    s.again(holder, note="확인 문장")
    write_xlsx(path, {"title": "인사기록", "rows": rows, "merge": [
        "A1:F1", "B2:C2", "E2:F2", "B3:C3", "E3:F3", "B4:C4", "E4:F4", "B5:F5", "B6:F6",
        "A7:F7", "A12:F12", "B16:F16"]})


def scholarship(s, path):
    rows = [["2026년 하반기 장학금 추천 대상자"],
            ["학교", "학년", "대상 학생", "생년월일", "학부모명", "예금주", "계좌(은행/번호)", "추천 사유"]]
    for i in range(1, 11):
        student, parent = s.name(), s.name()
        holder = s.again(parent, "labeled", "예금주")
        if i % 2:
            reason = f"{s.again(student, note='추천 사유')} 학생은 성실하여 추천함"
        else:
            reason = f"담임 {s.name('body_title', note='추천 사유 담임')} 교사 추천"
        rows.append([f"가온{_pick(s, ['초', '중', '고'])}", 1 + i % 3, student,
                     s.birth("iso", young=True), parent, holder, "농협 " + s.account(), reason])
    write_xlsx(path, {"title": "추천", "rows": rows, "merge": ["A1:H1"]})


def committee(s, path):
    rows = [["학교운영위원회 위원 명부"],
            ["구분", "위원 성명", "소속 및 직위", "휴대폰", "E-mail", "임기"]]
    for i in range(1, 13):
        rows.append([_pick(s, ["학부모위원", "교원위원", "지역위원"]), s.name(),
                     _pick(s, ["학부모", "교사", "지역 인사"]), s.phone(), s.email(),
                     "2026.4.1.~2028.3.31."])
    write_xlsx(path, {"title": "위원명부", "rows": rows, "merge": ["A1:F1"],
                      "header": f"작성: {s.name(note='머리글 작성자')}"})


def duty(s, path):
    rows = [["12월 당직 명령부"], ["날짜", "요일", "당직자", "비상 연락", "확인"]]
    for day in range(1, 21):
        rows.append([f"12. {day}.", "월화수목금토일"[day % 7], s.name(note="당직자 열"),
                     s.phone(), ""])
    write_xlsx(path, {"title": "당직", "rows": rows, "merge": ["A1:E1"]})


def receipt_log(s, path):
    rows = [["물품 수령 대장"], ["일자", "품명", "수량", "수령자", "서명"]]
    items = ["복사용지", "토너", "마스크", "교과서", "청소용품"]
    for i in range(1, 21):
        rows.append([f"2026-11-{i:02d}", _pick(s, items), 1 + i % 5,
                     s.name(note="수령자 열"), ""])
    write_xlsx(path, {"title": "수령대장", "rows": rows, "merge": ["A1:E1"]})


def refund(s, path):
    rows = [["학생 이름", "학부모 이름", "환불 금액", "은행", "환불 계좌", "연락처", "비고"]]
    for i in range(1, 16):
        student = s.name()
        note = "계좌 확인 필요" if i % 4 else f"{s.again(student)} 전출로 환불"
        rows.append([student, s.name(), 35000 + i * 100, _pick(s, ["농협", "우체국"]),
                     s.account(), s.number_phone(), note])
    write_xlsx(path, {"title": "급식비 환불", "rows": rows,
                      "comments": {"G2": f"{s.name('body_bare', note='메모')}에게 확인"}})


def attendance(s, path):
    rows = [["업무 협의회 참석 등록부"], ["일시: 2026. 11. 20.(금) 14:00"], [],
            ["소속", "직", "성  명", "연락처", "서명"]]
    for i in range(1, 16):
        rows.append([_pick(s, DEPTS), _pick(s, RANKS), s.name(spaced=i % 3 == 0), s.phone(), ""])
    write_xlsx(path, {"title": "등록부", "rows": rows, "merge": ["A1:E1", "A2:E2"]})


def complaints(s, path):
    rows = [["접수번호", "접수일", "민원인", "연락처", "주소", "민원 내용", "처리 담당"]]
    for i in range(1, 13):
        person = s.name()
        if i % 3 == 0:
            body = f"{s.again(person)}님이 통학로 개선을 요청함"
        elif i % 3 == 1:
            body = f"{s.name('body_title', note='민원 내용')} 선생님 관련 문의"
        else:
            body = f"자녀 {s.name('body_bare', note='민원 내용')}의 전학 절차 문의"
        rows.append([f"2026-{i:04d}", f"2026-11-{i:02d}", person, s.phone(), s.address(),
                     body, s.name(note="처리 담당 열")])
    write_xlsx(path, {"title": "민원대장", "rows": rows},
               {"title": "메모", "rows": [["참고"], [
                   f"추가 문의는 {s.name('body_title', note='둘째 시트')} 주무관 "
                   f"({s.phone(note='둘째 시트')})"]]})


FORMS = [contacts, students, payroll, training, personnel_card, scholarship, committee, duty,
         receipt_log, refund, attendance, complaints]

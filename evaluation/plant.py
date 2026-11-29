"""서식에 값을 심으면서 정답 표를 함께 만듭니다."""
from evaluation.scoring import Item, probes_for


class Sheet:
    """문서 하나의 정답 표."""

    def __init__(self, people, filename):
        self.people = people
        self.filename = filename
        self.items = []
        self.neutral = []
        self._details = {}

    def put(self, type_, value, group, variant="", note="", detail=()):
        self.items.append(Item(value, type_, group,
                               probes_for(type_, value, detail=detail), variant, note))
        return value

    def public(self, value):
        """기관 대표번호처럼 가려도, 남겨도 되는 값."""
        self.neutral.append(value)
        return value

    # ── 성명 ──
    def name(self, group="labeled", variant=None, note="", spaced=False):
        value, variant = self.people.name(variant)
        if spaced and variant != "foreign":
            value, variant = " ".join(value), "spaced"
        return self.put("name", value, group, variant, note)

    def again(self, value, group="repeat", note=""):
        """이미 심은 이름을 다른 곳에 한 번 더."""
        variant = next(i.variant for i in self.items if i.value == value)
        return self.put("name", value, group, variant, note)

    # ── 번호·주소 ──
    def rrn(self, note="", style="-"):
        value = self.people.rrn().replace("-", style)
        return self.put("rrn", value, "format", note=note)

    def phone(self, mobile=True, style=None, note=""):
        value = self.people.phone(mobile)
        if style is None:
            style = self.people.random.choices(["-", " ", ".", "", "()"], [80, 5, 5, 5, 5])[0]
        a, b, c = value.split("-")
        if style == "()":
            value = f"({a}) {b}-{c}" if not mobile else f"{a}){b}-{c}"
        elif style == "+82":
            value = f"+82 {a[1:]}-{b}-{c}"
        else:
            value = style.join((a, b, c))
        return self.put("phone", value, "format", note=note)

    def number_phone(self, note=""):
        """숫자 칸에 저장되어 앞자리 0 이 빠진 휴대전화."""
        value = int(self.people.phone().replace("-", ""))
        self.put("phone", str(value), "format", note=note)
        return value

    def email(self, note=""):
        return self.put("email", self.people.email(), "format", note=note)

    def account(self, group="labeled", note=""):
        return self.put("account", self.people.account(), group, note=note)

    def address(self, group="labeled", note=""):
        value, detail = self.people.address()
        return self.put("address", value, group, note=note, detail=detail)

    def birth(self, style=None, group="labeled", note="", young=False):
        date = self.people.birth(young)
        y, m, d = date.year, date.month, date.day
        styles = {"iso": f"{y}-{m:02d}-{d:02d}", "dots": f"{y}.{m:02d}.{d:02d}.",
                  "loose": f"{y}. {m}. {d}.", "korean": f"{y}년 {m}월 {d}일",
                  "six": f"{date:%y%m%d}", "short": f"{date:%y.%m.%d}",
                  "apostrophe": f"'{y % 100:02d}.{m}.{d}."}
        if style is None:
            style = self.people.random.choice(list(styles))
        return self.put("birth", styles[style], group, note=note)

    def birth_date(self, young=False, note=""):
        """엑셀 날짜 칸에 넣을 date."""
        date = self.people.birth(young)
        self.put("birth", date.isoformat(), "labeled", note=note)
        return date

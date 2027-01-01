"""형식 처리기와 탐지 엔진이 함께 쓰는 공통 자료 구조."""
from dataclasses import dataclass, field

# 유형: (화면 이름, 기본 선택)
TYPES = {
    "name": ("성명", True),
    "birth": ("생년월일", True),
    "rrn": ("주민·외국인등록번호", True),
    "address": ("주소", True),
    "phone": ("연락처", True),
    "email": ("이메일", True),
    "account": ("계좌번호", True),
    "passport": ("여권번호", True),
    "license": ("운전면허번호", True),
    "card": ("카드번호", True),
    "vehicle": ("차량번호", False),
    "idnum": ("학번·사번·개인번호", False),
    "ip": ("IP 주소", False),
    "quasi": ("준식별자(나이·성별·학년·반)", False),
}
CUSTOM = "custom"
CUSTOM_LABEL = "사용자 사전"
MANUAL = "manual"               # 확인 화면에서 직접 그린 상자
MANUAL_LABEL = "직접 지정"


def type_label(type_):
    if type_ == MANUAL:
        return MANUAL_LABEL
    return TYPES[type_][0] if type_ in TYPES else CUSTOM_LABEL


HIGH, MEDIUM, LOW = 3, 2, 1
CONFIDENCE_LABEL = {HIGH: "높음", MEDIUM: "중간", LOW: "낮음"}
LEVELS = {"conservative": HIGH, "standard": MEDIUM, "aggressive": LOW}

METHODS = {"pseudo": "가명화", "mask": "가리기", "partial": "부분 가리기"}

DEFAULT_METHOD = "pseudo"


def default_enabled():
    return {key for key, (_, on) in TYPES.items() if on}


@dataclass
class Options:
    enabled: set = field(default_factory=default_enabled)
    methods: dict = field(default_factory=dict)
    level: str = "standard"
    add_words: list = field(default_factory=list)
    exclude_words: list = field(default_factory=list)
    exclude_org: bool = False
    given_name_only: bool = False
    share_names: bool = False
    address_scope: str = "all"      # "all" 전체 / "detail" 상세주소만
    mask_length: str = "keep"       # "keep" 원문 길이 / "fixed" ■■■
    keep_region: bool = True        # 가명 주소에서 시도·시군구 유지
    clean_doc_info: bool = True

    def method_for(self, type_):
        return self.methods.get(type_, DEFAULT_METHOD)


@dataclass
class TextUnit:
    """글자 덩어리 하나 (셀, 문단, PDF의 한 줄 등)."""
    id: str
    text: str
    location: str


@dataclass
class Cell:
    row: int
    col: int
    unit_ids: list
    rowspan: int = 1
    colspan: int = 1


@dataclass
class Grid:
    name: str
    cells: list
    vertical: bool = True   # False 이면 '라벨의 오른쪽' 규칙만 적용


@dataclass
class Document:
    units: dict = field(default_factory=dict)
    grids: list = field(default_factory=list)

    def add_unit(self, unit):
        self.units[unit.id] = unit
        return unit

    def add_grid(self, name, cells, vertical=True):
        self.grids.append(Grid(name, cells, vertical))


@dataclass
class Detection:
    unit_id: str
    start: int
    end: int
    type: str
    confidence: int
    reason: str
    original: str
    selected: bool = True
    replacement: str = None
    method: str = None
    decided: bool = False           # 검토 창에서 사용자가 확인한 자리
    organisation: bool = False      # '기관 주소·전화는 남기기' 때문에 끈 자리

"""주 화면 오른쪽의 옵션."""
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from core.model import METHODS, TYPES
from ui import theme
COMMON_TYPES = ("name", "birth", "rrn", "address", "phone", "email", "account")
METHOD_KEYS = {label: key for key, label in METHODS.items()}
EXAMPLES = {"pseudo": "홍길동 → 이준영", "mask": "홍길동 → ■■■", "partial": "홍길동 → 홍○동"}
MIXED = "항목마다 방법이 다릅니다."
_FLAGS = ("clean_doc_info", "exclude_org", "given_name_only", "share_names", "keep_region")


class OptionsPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent, settings, on_words, on_load=lambda: None, on_clear=lambda: None,
                 on_restore=lambda: None):
        super().__init__(parent, width=370, fg_color=theme.BG)
        self._make_variables(settings)
        self._build(on_words, on_load, on_clear, on_restore)

    def _make_variables(self, s):
        o = s.options
        self.type_vars = {k: tk.BooleanVar(self, k in o.enabled) for k in TYPES}
        self.method_vars = {k: tk.StringVar(self, METHODS[o.method_for(k)]) for k in TYPES}
        self.level_var = tk.StringVar(self, o.level)
        self.scope_var = tk.StringVar(self, o.address_scope)
        self.length_var = tk.StringVar(self, o.mask_length)
        self.flags = {name: tk.BooleanVar(self, getattr(o, name)) for name in _FLAGS}
        self.review_var = tk.BooleanVar(self, s.review_first)
        self.instant_var = tk.BooleanVar(self, s.instant)
        self.report_var = tk.BooleanVar(self, s.report)
        self.mapping_var = tk.BooleanVar(self, s.save_mapping)

    def apply_to(self, settings):
        """화면의 값을 settings 에 적습니다."""
        o = settings.options
        o.enabled = {k for k, v in self.type_vars.items() if v.get()}
        o.methods = {k: METHOD_KEYS[v.get()] for k, v in self.method_vars.items()}
        o.level = self.level_var.get()
        o.address_scope = self.scope_var.get()
        o.mask_length = self.length_var.get()
        for name, variable in self.flags.items():
            setattr(o, name, variable.get())
        settings.review_first = self.review_var.get()
        settings.instant = self.instant_var.get()
        settings.report = self.report_var.get()
        settings.save_mapping = self.mapping_var.get()

    def _build_method(self):
        """모든 항목의 처리 방법을 한 번에 고릅니다."""
        table = theme.FormTable(self, title_width=96)
        table.pack(fill="x", pady=(0, 12), padx=(0, 4))
        body = table.row("처리 방법")
        line = ctk.CTkFrame(body)
        line.pack(anchor="w")
        self.all_var = tk.StringVar(self)
        for value in METHODS:
            ctk.CTkRadioButton(line, text=METHODS[value], value=value, variable=self.all_var, width=0,
                               command=self._set_all, **theme.RADIO).pack(side="left", padx=(0, 10))
        self.example = ctk.CTkLabel(body, text="", font=theme.font(12), text_color=theme.SUB, height=20)
        self.example.pack(anchor="w")
        for variable in self.method_vars.values():
            variable.trace_add("write", lambda *_: self._show_method())
        self._show_method()

    def _set_all(self):
        label = METHODS[self.all_var.get()]
        for variable in self.method_vars.values():
            variable.set(label)

    def _show_method(self):
        used = {METHOD_KEYS[v.get()] for v in self.method_vars.values()}
        one = used.pop() if len(used) == 1 else ""
        self.all_var.set(one)
        self.example.configure(text=f"예: {EXAMPLES[one]}" if one else MIXED)

    def show_mapping(self, text):
        """불러온 대응표의 '파일 이름 · N건'. 비우면 해제 단추를 숨깁니다."""
        self.loaded_label.configure(text=text or "불러오면 같은 사람에게 같은 가명을 씁니다.")
        if text:
            self.clear_button.pack(side="left", padx=(6, 0))
        else:
            self.clear_button.pack_forget()

    def _build(self, on_words, on_load, on_clear, on_restore):
        self.type_checks = {}
        self._build_method()
        self._build_types()
        table = theme.FormTable(self, title_width=96)
        table.pack(fill="x", pady=(12, 0), padx=(0, 4))

        def radios(title, variable, choices):
            body = table.row(title)
            for value, text in choices:
                ctk.CTkRadioButton(body, text=text, value=value, variable=variable, width=0,
                                   **theme.RADIO).pack(side="left", padx=(0, 10))

        def checks(title, items):
            body = table.row(title)
            for text, variable, command in items:
                ctk.CTkCheckBox(body, text=text, variable=variable, command=command, height=22,
                                **theme.CHECK).pack(anchor="w")

        radios("탐지 강도", self.level_var, (("conservative", "보수적"), ("standard", "표준"),
                                          ("aggressive", "적극적")))
        radios("주소 범위", self.scope_var, (("all", "전체"), ("detail", "상세주소만")))
        radios("가리기 글자 수", self.length_var, (("keep", "원문 길이"), ("fixed", "고정 (■■■)")))
        ctk.CTkButton(table.row("사용자 사전"), text="편집", width=52, height=theme.BUTTON_H,
                      command=on_words).pack(anchor="w")
        checks("저장할 때", (("문서 정보(작성자 등) 지우기", self.flags["clean_doc_info"], None),
                          ("검토하고 저장 (권장)", self.review_var, None),
                          ("끌어다 놓으면 바로 처리", self.instant_var, None),
                          ("결과 보고서(xlsx) 저장", self.report_var, None)))
        checks("고급", (("여러 파일에서 찾은\n이름 함께 처리", self.flags["share_names"], None),
                      ("성을 뺀 이름(길동이)도 처리", self.flags["given_name_only"], None),
                      ("기관 주소·전화는 남기기", self.flags["exclude_org"], None),
                      ("가명 주소에서 시·군·구 유지", self.flags["keep_region"], None)))
        body = table.row("대응표")
        ctk.CTkCheckBox(body, text="원문↔가명 대응표 저장", variable=self.mapping_var, height=22,
                        command=self._mapping_toggled, **theme.CHECK).pack(anchor="w")
        line = ctk.CTkFrame(body)
        line.pack(anchor="w", pady=(4, 0))
        self.load_button = ctk.CTkButton(line, text="이전 대응표 불러오기", width=140,
                                         height=theme.BUTTON_H, command=on_load)
        self.load_button.pack(side="left")
        self.clear_button = ctk.CTkButton(line, text="해제", width=48, height=theme.BUTTON_H,
                                          command=on_clear)
        self.loaded_label = ctk.CTkLabel(body, text="", font=theme.font(12), text_color=theme.SUB,
                                         height=20, wraplength=240, justify="left")
        self.loaded_label.pack(anchor="w")
        self.restore_button = ctk.CTkButton(body, text="원문으로 되돌리기", width=140,
                                            height=theme.BUTTON_H, command=on_restore)
        self.restore_button.pack(anchor="w", pady=(4, 0))
        self.show_mapping("")

    def _build_types(self):
        """탐지 항목 표. 제목 줄 아래에 항목마다 체크와 처리 방법이 있습니다."""
        table = tk.Frame(self)
        theme.paint(table, bg=theme.LINE)
        table.pack(fill="x", padx=(0, 4))
        table.columnconfigure(0, weight=1)

        def cell(row, column, color=theme.BG, span=1):
            holder = tk.Frame(table)
            theme.paint(holder, bg=color)
            holder.grid(row=row, column=column, columnspan=span, sticky="nsew",
                        padx=(1, 1 if column + span == 2 else 0), pady=(1 if row == 0 else 0, 1))
            body = ctk.CTkFrame(holder, fg_color=color, bg_color=color)
            body.pack(fill="both", expand=True, padx=6, pady=3)
            return holder, body

        head = cell(0, 0, theme.HEAD_BG, span=2)[1]
        ctk.CTkLabel(head, text="탐지 항목", font=theme.font(13, "bold")).pack(side="left", padx=(2, 8))
        ctk.CTkLabel(head, text="PDF는 항상 가리기로 처리합니다.", font=theme.font(12),
                     text_color=theme.SUB).pack(side="left")

        extra = []      # [더 보기]를 누르면 나오는 칸
        keys = [*COMMON_TYPES, *(k for k in TYPES if k not in COMMON_TYPES)]
        for row, key in enumerate(keys, start=1):
            left_holder, left = cell(row, 0)
            right_holder, right = cell(row, 1)
            check = ctk.CTkCheckBox(left, text=TYPES[key][0], variable=self.type_vars[key],
                                    command=self._rrn_toggled if key == "rrn" else None, **theme.CHECK)
            check.pack(side="left")
            box = theme.option_menu(right, values=list(METHODS.values()), width=110,
                                    variable=self.method_vars[key])[0]
            box.pack()
            self.type_checks[key] = check
            if key not in COMMON_TYPES:
                extra += [left_holder, right_holder]
        for holder in extra:
            holder.grid_remove()

        def toggle_more():
            show = not extra[0].winfo_manager()
            for holder in extra:
                holder.grid() if show else holder.grid_remove()
            more_button.configure(text="접기" if show else "더 보기")

        more_button = theme.link_button(cell(len(keys) + 1, 0, span=2)[1], "더 보기", toggle_more)
        more_button.pack(side="left")

    def _rrn_toggled(self):
        if not self.type_vars["rrn"].get() and not messagebox.askyesno(
                "확인", "주민·외국인등록번호를 가리지 않습니다.\n결과 파일에 번호가 그대로 남습니다.\n\n"
                      "끄시겠습니까?", icon="warning", parent=self.winfo_toplevel()):
            self.type_vars["rrn"].set(True)

    def _mapping_toggled(self):
        if self.mapping_var.get() and not messagebox.askyesno(
                "대응표 저장", "대응표는 비식별화한 값을 다시 원래대로 알아낼 수 있는 열쇠입니다.\n"
                          "반드시 결과 파일과 따로, 안전한 곳에 보관하세요.\n\n저장하시겠습니까?",
                icon="warning", parent=self.winfo_toplevel()):
            self.mapping_var.set(False)

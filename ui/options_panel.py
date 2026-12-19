"""주 화면 오른쪽의 옵션."""
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk

from core.model import METHODS, TYPES

BG = "#EEF1F6"
MUTED = "#667085"
COMMON_TYPES = ("name", "birth", "rrn", "address", "phone", "email", "account")
METHOD_KEYS = {label: key for key, label in METHODS.items()}
_FLAGS = ("clean_doc_info", "exclude_org", "given_name_only", "share_names", "keep_region")


class OptionsPanel(ctk.CTkScrollableFrame):
    def __init__(self, parent, settings, on_words):
        super().__init__(parent, width=370, fg_color="white", label_text="옵션")
        self._make_variables(settings)
        self._build(on_words)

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

    def _build(self, on_words):
        def title(text):
            ctk.CTkLabel(self, text=text, anchor="w",
                         font=ctk.CTkFont(size=14, weight="bold")).pack(fill="x", pady=(10, 4))

        def note(text):
            ctk.CTkLabel(self, text=text, anchor="w", justify="left", text_color=MUTED,
                         font=ctk.CTkFont(size=11), wraplength=340).pack(fill="x")

        def type_row(parent, key):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", pady=2)
            command = self._rrn_toggled if key == "rrn" else None
            check = ctk.CTkCheckBox(row, text=TYPES[key][0], variable=self.type_vars[key],
                                    command=command)
            check.pack(side="left")
            ctk.CTkOptionMenu(row, values=list(METHODS.values()), width=120,
                              variable=self.method_vars[key]).pack(side="right")
            self.type_checks[key] = check

        def radios(variable, choices):
            row = ctk.CTkFrame(self, fg_color="transparent")
            row.pack(fill="x")
            for value, text in choices:
                ctk.CTkRadioButton(row, text=text, value=value, variable=variable,
                                   width=60).pack(side="left", padx=(0, 14), pady=2)

        def check(text, variable, command=None):
            ctk.CTkCheckBox(self, text=text, variable=variable,
                            command=command).pack(anchor="w", pady=3)

        self.type_checks = {}
        title("탐지 항목")
        note("PDF 파일은 선택과 관계없이 '가리기'로 처리합니다.")
        for key in COMMON_TYPES:
            type_row(self, key)
        holder = ctk.CTkFrame(self, fg_color="transparent")
        holder.pack(fill="x")
        more = ctk.CTkFrame(holder, fg_color="transparent")
        for key in TYPES:
            if key not in COMMON_TYPES:
                type_row(more, key)

        def toggle_more():
            if more.winfo_manager():
                more.pack_forget()
                holder.configure(height=1)
                more_button.configure(text="더 보기 ▼")
            else:
                more.pack(fill="x")
                more_button.configure(text="접기 ▲")

        holder.configure(height=1)
        more_button = ctk.CTkButton(self, text="더 보기 ▼", fg_color="transparent",
                                    text_color="#1F6AA5", hover_color=BG, command=toggle_more)
        more_button.pack(anchor="w")

        title("탐지 강도")
        radios(self.level_var, (("conservative", "보수적"), ("standard", "표준"),
                                ("aggressive", "적극적")))
        title("주소 범위")
        radios(self.scope_var, (("all", "전체"), ("detail", "상세주소만")))
        title("가리기 글자 수")
        radios(self.length_var, (("keep", "원문 길이"), ("fixed", "고정 (■■■)")))

        ctk.CTkButton(self, text="사용자 사전 편집", command=on_words).pack(anchor="w", pady=(14, 8))
        check("문서 정보(작성자 등) 지우기", self.flags["clean_doc_info"])
        check("검토하고 저장 (권장)", self.review_var)
        check("끌어다 놓으면 바로 처리", self.instant_var)
        check("결과 보고서(xlsx) 저장", self.report_var)

        title("고급")
        check("여러 파일에서 찾은 이름 함께 처리", self.flags["share_names"])
        check("성을 뺀 이름(길동이)도 처리", self.flags["given_name_only"])
        check("기관 주소·전화는 남기기", self.flags["exclude_org"])
        check("가명 주소에서 시·군·구 유지", self.flags["keep_region"])
        check("원문↔가명 대응표 저장", self.mapping_var, self._mapping_toggled)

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

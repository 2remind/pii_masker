# -*- coding: utf-8 -*-
"""
개인정보 비식별화 도우미
 - 엑셀(.xlsx/.xlsm) · 한글(.hwpx) · PDF 파일을 끌어다 놓고 [비식별화 시작]을 누르면
   개인정보를 가리거나 가명으로 바꾼 새 파일을 저장합니다. 원본은 바꾸지 않습니다.
 - 모든 처리는 이 PC 안에서만 합니다. (인터넷은 새 버전 확인에만 사용)
"""
import copy
import os
import queue
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

from core.model import CONFIDENCE_LABEL, METHODS, TYPES, Options, type_label
from core.pipeline import (DEFAULT_SUFFIX, FAILED, handler_class, process_files,
                           write_mapping, write_report)
from core.replacer import Replacer
from core.settings import load_settings, save_settings, split_words, valid_suffix
from core.update import fetch_version_info, is_newer
from scan_review import ScanReviewWindow

APP_NAME = "개인정보 비식별화 도우미"
CURRENT_VERSION = "1.0.0"
VERSION_INFO_SOURCE = "https://raw.githubusercontent.com/2remind/pii_masker/main/version.json"

FONT = "Malgun Gothic"
BG = "#EEF1F6"
MUTED = "#667085"
OUT_FOLDER_NAME = "비식별화 결과"
COMMON_TYPES = ("name", "birth", "rrn", "address", "phone", "email", "account")
METHOD_KEYS = {label: key for key, label in METHODS.items()}
LIMIT_NOTICE = ("자동 탐지는 100%가 아닙니다.\n"
                "결과 파일을 직접 열어 확인한 뒤에 배포하세요.")


def default_config_path():
    """실행 파일 옆의 config.json. 쓸 수 없는 위치면 사용자 폴더를 씁니다."""
    base = os.path.dirname(os.path.abspath(
        sys.executable if getattr(sys, "frozen", False) else __file__))
    path = os.path.join(base, "config.json")
    if os.access(base, os.W_OK):
        return path
    return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                        "pii_masker", "config.json")


def open_folder(path):
    if os.path.isdir(path):
        os.startfile(path)


class ReviewWindow(ctk.CTkToplevel):
    """저장 전 검토: 탐지 목록을 보고 처리할 항목을 고릅니다. 원문은 일부만 보여 줍니다."""

    def __init__(self, parent, path, document, detections, finish):
        super().__init__(parent)
        self.title(f"검토 — {os.path.basename(path)}")
        self.geometry("860x560")
        self.detections = detections
        self.finish = finish
        self.protocol("WM_DELETE_WINDOW", self.cancel)

        ctk.CTkLabel(self, text="줄을 누르면 처리 여부가 바뀝니다. 낮은 신뢰도 항목은 직접 선택해야 처리됩니다.",
                     anchor="w").pack(fill="x", padx=14, pady=(10, 4))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=14, pady=10)
        for text, command, side in (("모두 선택", lambda: self.set_all(True), "left"),
                                    ("모두 해제", lambda: self.set_all(False), "left"),
                                    ("이 파일 건너뛰기", self.cancel, "right"),
                                    ("선택대로 처리", self.accept, "right")):
            ctk.CTkButton(bar, text=text, width=130, command=command).pack(side=side, padx=4)

        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=14)
        columns = (("use", "처리", 50), ("where", "위치", 240), ("type", "유형", 150),
                   ("preview", "미리보기", 260), ("confidence", "신뢰도", 70))
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                                 selectmode="browse")
        for key, title, width in columns:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, anchor="center" if width < 100 else "w")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)

        preview = Replacer(Options(), seed=0)
        for index, d in enumerate(detections):
            self.tree.insert("", "end", iid=str(index), values=(
                self._mark(d), document.units[d.unit_id].location, type_label(d.type),
                preview.replace(d.type, d.original, "partial").replace("\n", " "),
                CONFIDENCE_LABEL[d.confidence]))
        self.tree.bind("<ButtonRelease-1>", self._clicked)
        self.tree.bind("<space>", lambda e: self.toggle(self.tree.focus()))

    @staticmethod
    def _mark(detection):
        return "☑" if detection.selected else "☐"

    def _clicked(self, event):
        if self.tree.identify_region(event.x, event.y) == "cell":
            self.toggle(self.tree.identify_row(event.y))

    def toggle(self, row):
        if row:
            d = self.detections[int(row)]
            d.selected = not d.selected
            self.tree.set(row, "use", self._mark(d))

    def set_all(self, value):
        for row in self.tree.get_children():
            self.detections[int(row)].selected = value
            self.tree.set(row, "use", "☑" if value else "☐")

    def accept(self):
        self._close(True)

    def cancel(self):
        self._close(False)

    def _close(self, result):
        self.grab_release()
        self.destroy()
        self.finish(result)


class WordsWindow(ctk.CTkToplevel):
    """사용자 사전 편집."""

    def __init__(self, parent, options, saved):
        super().__init__(parent)
        self.title("사용자 사전")
        self.geometry("620x460")
        self.options, self.saved = options, saved
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=14, pady=10)
        ctk.CTkButton(bar, text="취소", width=100, command=self.destroy).pack(side="right", padx=4)
        ctk.CTkButton(bar, text="저장", width=100, command=self.save).pack(side="right", padx=4)
        self.boxes = []
        for title, words in (("추가로 가릴 단어 (한 줄에 하나)\n무조건 처리합니다.", options.add_words),
                             ("가리지 않을 단어 (한 줄에 하나)\n기관명, 대표 전화번호 등",
                              options.exclude_words)):
            column = ctk.CTkFrame(self, fg_color="transparent")
            column.pack(side="left", fill="both", expand=True, padx=10, pady=(10, 0))
            ctk.CTkLabel(column, text=title, justify="left", anchor="w").pack(fill="x")
            box = ctk.CTkTextbox(column, border_width=1)
            box.pack(fill="both", expand=True, pady=6)
            box.insert("1.0", "\n".join(words))
            self.boxes.append(box)
        self.after(100, self.grab_set)

    def save(self):
        self.options.add_words = split_words(self.boxes[0].get("1.0", "end"))
        self.options.exclude_words = split_words(self.boxes[1].get("1.0", "end"))
        self.saved()
        self.destroy()


class App(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, config_path=None, startup=True):
        """startup=False 이면 처음 안내와 새 버전 확인을 하지 않습니다. (시험용)"""
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        self.config_path = config_path or default_config_path()
        self.settings = load_settings(self.config_path)
        self.files = []
        self.results = {}
        self.running = False
        self.review_window = None
        self.scan_review_window = None
        self.messages = queue.Queue()

        self.title(f"{APP_NAME} v{CURRENT_VERSION}")
        self.geometry("1180x760")
        self.minsize(1000, 640)
        self.configure(fg_color=BG)
        self._make_variables()
        self._build_bottom()
        self._build_options()
        self._build_files()
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self._dropped)
        self.protocol("WM_DELETE_WINDOW", self._close)
        if startup:
            self.after(300, self._first_notice)
            self._check_update()

    # ───────────────────────── 화면 구성 ─────────────────────────
    def _make_variables(self):
        s, o = self.settings, self.settings.options
        self.type_vars = {k: tk.BooleanVar(self, k in o.enabled) for k in TYPES}
        self.method_vars = {k: tk.StringVar(self, METHODS[o.method_for(k)]) for k in TYPES}
        self.level_var = tk.StringVar(self, o.level)
        self.scope_var = tk.StringVar(self, o.address_scope)
        self.length_var = tk.StringVar(self, o.mask_length)
        self.flags = {name: tk.BooleanVar(self, getattr(o, name)) for name in
                      ("clean_doc_info", "exclude_org", "given_name_only", "share_names",
                       "keep_region")}
        self.review_var = tk.BooleanVar(self, s.review)
        self.instant_var = tk.BooleanVar(self, s.instant)
        self.report_var = tk.BooleanVar(self, s.report)
        self.mapping_var = tk.BooleanVar(self, s.save_mapping)
        self.out_dir = tk.StringVar(self, s.out_dir)
        self.suffix = tk.StringVar(self, s.suffix)

    def _build_bottom(self):
        bottom = ctk.CTkFrame(self, fg_color="white", corner_radius=0)
        bottom.pack(side="bottom", fill="x")
        row = ctk.CTkFrame(bottom, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(10, 4))
        ctk.CTkLabel(row, text="저장 폴더").pack(side="left")
        ctk.CTkEntry(row, textvariable=self.out_dir).pack(side="left", fill="x", expand=True, padx=8)
        self.browse_button = ctk.CTkButton(row, text="찾기", width=70, command=self._browse)
        self.browse_button.pack(side="left")
        ctk.CTkLabel(row, text="파일 이름: 원본이름 +").pack(side="left", padx=(16, 6))
        ctk.CTkEntry(row, textvariable=self.suffix, width=110).pack(side="left")

        row = ctk.CTkFrame(bottom, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=(4, 12))
        ctk.CTkButton(row, text="폴더 열기", width=110, height=38, fg_color="#475467",
                      command=lambda: open_folder(self.out_dir.get())).pack(side="right")
        self.start_button = ctk.CTkButton(
            row, text="비식별화 시작", width=170, height=38,
            font=ctk.CTkFont(size=15, weight="bold"), command=self.start)
        self.start_button.pack(side="right", padx=10)
        self.progress = ctk.CTkProgressBar(row, width=260)
        self.progress.set(0)
        self.progress.pack(side="left")
        self.status = ctk.CTkLabel(row, text="파일을 끌어다 놓으세요.", text_color=MUTED, anchor="w")
        self.status.pack(side="left", padx=12, fill="x", expand=True)

    def _build_options(self):
        panel = ctk.CTkScrollableFrame(self, width=370, fg_color="white", label_text="옵션")
        panel.pack(side="right", fill="y", padx=(0, 12), pady=12)

        def title(text):
            ctk.CTkLabel(panel, text=text, anchor="w",
                         font=ctk.CTkFont(size=14, weight="bold")).pack(fill="x", pady=(10, 4))

        def note(text):
            ctk.CTkLabel(panel, text=text, anchor="w", justify="left", text_color=MUTED,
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
            row = ctk.CTkFrame(panel, fg_color="transparent")
            row.pack(fill="x")
            for value, text in choices:
                ctk.CTkRadioButton(row, text=text, value=value, variable=variable,
                                   width=60).pack(side="left", padx=(0, 14), pady=2)

        def check(text, variable, command=None):
            ctk.CTkCheckBox(panel, text=text, variable=variable,
                            command=command).pack(anchor="w", pady=3)

        self.type_checks = {}
        title("탐지 항목")
        note("PDF 파일은 선택과 관계없이 '가리기'로 처리합니다.")
        for key in COMMON_TYPES:
            type_row(panel, key)
        holder = ctk.CTkFrame(panel, fg_color="transparent")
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
        more_button = ctk.CTkButton(panel, text="더 보기 ▼", fg_color="transparent",
                                    text_color="#1F6AA5", hover_color=BG, command=toggle_more)
        more_button.pack(anchor="w")

        title("탐지 강도")
        radios(self.level_var, (("conservative", "보수적"), ("standard", "표준"),
                                ("aggressive", "적극적")))
        title("주소 범위")
        radios(self.scope_var, (("all", "전체"), ("detail", "상세주소만")))
        title("가리기 글자 수")
        radios(self.length_var, (("keep", "원문 길이"), ("fixed", "고정 (■■■)")))

        ctk.CTkButton(panel, text="사용자 사전 편집",
                      command=lambda: WordsWindow(self, self.settings.options, self._save)
                      ).pack(anchor="w", pady=(14, 8))
        check("문서 정보(작성자 등) 지우기", self.flags["clean_doc_info"])
        check("저장 전 검토 화면 보기", self.review_var)
        check("끌어다 놓으면 바로 처리", self.instant_var)
        check("결과 보고서(xlsx) 저장", self.report_var)

        title("고급")
        check("여러 파일에서 찾은 이름 함께 처리", self.flags["share_names"])
        check("성을 뺀 이름(길동이)도 처리", self.flags["given_name_only"])
        check("기관 주소·전화는 남기기", self.flags["exclude_org"])
        check("가명 주소에서 시·군·구 유지", self.flags["keep_region"])
        check("원문↔가명 대응표 저장", self.mapping_var, self._mapping_toggled)

    def _build_files(self):
        left = ctk.CTkFrame(self, fg_color="white")
        left.pack(side="left", fill="both", expand=True, padx=12, pady=12)
        ctk.CTkLabel(left, text="파일 목록", anchor="w",
                     font=ctk.CTkFont(size=16, weight="bold")).pack(fill="x", padx=14, pady=(10, 4))
        bar = ctk.CTkFrame(left, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=14, pady=10)
        self.file_buttons = []
        for text, command in (("파일 추가", self._choose), ("삭제", self.remove_selected),
                              ("목록 비우기", self.clear_files)):
            button = ctk.CTkButton(bar, text=text, width=110, command=command)
            button.pack(side="left", padx=(0, 8))
            self.file_buttons.append(button)
        ctk.CTkLabel(bar, text="줄을 두 번 누르면 안내를 볼 수 있습니다.", text_color=MUTED,
                     font=ctk.CTkFont(size=11)).pack(side="right")

        frame = ctk.CTkFrame(left, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=14)
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        style = ttk.Style(self)
        style.configure("Treeview", rowheight=int(28 * scale), font=(FONT, 10))
        style.configure("Treeview.Heading", font=(FONT, 10, "bold"))
        columns = (("file", "파일명", 280), ("format", "형식", 70),
                   ("status", "상태", 90), ("found", "탐지", 170))
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings")
        for key, title_, width in columns:
            self.tree.heading(key, text=title_)
            self.tree.column(key, width=int(width * scale),
                             anchor="w" if key in ("file", "found") else "center")
        self.tree.tag_configure(FAILED, foreground="#B42318")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.hint = ctk.CTkLabel(self.tree, text="여기에 파일을 끌어다 놓으세요\n(xlsx · xlsm · hwpx · pdf)",
                                 text_color=MUTED, fg_color="white",
                                 font=ctk.CTkFont(size=16))
        self.hint.place(relx=0.5, rely=0.45, anchor="center")
        self.tree.bind("<Delete>", lambda e: self.remove_selected())
        self.tree.bind("<Double-1>", self._show_detail)

    # ───────────────────────── 파일 목록 ─────────────────────────
    def add_files(self, paths):
        """지원하는 파일만 목록에 담습니다. 제외한 파일 이름 목록을 돌려줍니다."""
        if self.running:
            return []
        skipped = []
        for path in paths:
            path = os.path.abspath(path)
            if os.path.isdir(path):
                self.add_files([os.path.join(path, n) for n in sorted(os.listdir(path))
                                if handler_class(n) and not n.startswith("~")])
                continue
            cls = handler_class(path)
            if not cls or not os.path.isfile(path):
                skipped.append(os.path.basename(path))
            elif path not in self.files:
                self.files.append(path)
                self.tree.insert("", "end", iid=path, values=(
                    os.path.basename(path), cls.format_name, "대기", ""))
        self._update_hint()
        return skipped

    def remove_selected(self):
        if self.running:
            return
        for item in self.tree.selection():
            self.files.remove(item)
            self.results.pop(item, None)
            self.tree.delete(item)
        self._update_hint()

    def clear_files(self):
        if self.running:
            return
        self.files.clear()
        self.results.clear()
        self.tree.delete(*self.tree.get_children())
        self.progress.set(0)
        self.status.configure(text="파일을 끌어다 놓으세요.")
        self._update_hint()

    def _update_hint(self):
        if self.files:
            self.hint.place_forget()
        else:
            self.hint.place(relx=0.5, rely=0.45, anchor="center")

    def _add_and_report(self, paths):
        skipped = self.add_files(paths)
        if skipped:
            messagebox.showinfo(
                "지원하지 않는 형식",
                "다음 파일은 제외했습니다. (xlsx · xlsm · hwpx · pdf 만 지원)\n"
                "hwp·xls 파일은 hwpx·xlsx 로 저장한 뒤 넣어 주세요.\n\n"
                + "\n".join(skipped[:10]), parent=self)

    def _choose(self):
        paths = filedialog.askopenfilenames(
            parent=self, title="파일 추가",
            filetypes=[("지원하는 파일", "*.xlsx *.xlsm *.hwpx *.pdf"), ("모든 파일", "*.*")])
        self._add_and_report(paths)

    def _dropped(self, event):
        if self.running:
            return
        before = len(self.files)
        self._add_and_report(self.tk.splitlist(event.data))
        if self.instant_var.get() and len(self.files) > before:
            self.start(self.files[before:])

    def _show_detail(self, event):
        row = self.tree.identify_row(event.y)
        result = self.results.get(row)
        if not result:
            return
        counts = {}
        for item in result.items:
            counts[item.type] = counts.get(item.type, 0) + 1
        lines = [f"상태: {result.status}"]
        lines += [f" · {type_label(t)} {n}건" for t, n in counts.items()]
        if result.warnings:
            lines += ["", "[안내]"] + [f" · {w}" for w in result.warnings]
        if result.output:
            lines += ["", f"저장: {result.output}"]
        messagebox.showinfo(os.path.basename(row), "\n".join(lines), parent=self)

    # ───────────────────────── 설정 ─────────────────────────
    def collect_settings(self):
        s, o = self.settings, self.settings.options
        o.enabled = {k for k, v in self.type_vars.items() if v.get()}
        o.methods = {k: METHOD_KEYS[v.get()] for k, v in self.method_vars.items()}
        o.level = self.level_var.get()
        o.address_scope = self.scope_var.get()
        o.mask_length = self.length_var.get()
        for name, variable in self.flags.items():
            setattr(o, name, variable.get())
        s.review = self.review_var.get()
        s.instant = self.instant_var.get()
        s.report = self.report_var.get()
        s.save_mapping = self.mapping_var.get()
        s.out_dir = self.out_dir.get().strip()
        s.suffix = self.suffix.get()
        return s

    def _save(self):
        save_settings(self.collect_settings(), self.config_path)

    def _browse(self):
        folder = filedialog.askdirectory(parent=self, title="저장 폴더")
        if folder:
            self.out_dir.set(os.path.normpath(folder))

    def _rrn_toggled(self):
        if not self.type_vars["rrn"].get() and not messagebox.askyesno(
                "확인", "주민·외국인등록번호를 가리지 않습니다.\n결과 파일에 번호가 그대로 남습니다.\n\n"
                      "끄시겠습니까?", icon="warning", parent=self):
            self.type_vars["rrn"].set(True)

    def _mapping_toggled(self):
        if self.mapping_var.get() and not messagebox.askyesno(
                "대응표 저장", "대응표는 비식별화한 값을 다시 원래대로 알아낼 수 있는 열쇠입니다.\n"
                          "반드시 결과 파일과 따로, 안전한 곳에 보관하세요.\n\n저장하시겠습니까?",
                icon="warning", parent=self):
            self.mapping_var.set(False)

    def _first_notice(self):
        if not self.settings.notice_shown:
            messagebox.showinfo("사용 전에 읽어 주세요", LIMIT_NOTICE, parent=self)
            self.settings.notice_shown = True
            self._save()

    def _check_update(self):
        found = queue.Queue()

        def worker():
            info = fetch_version_info(VERSION_INFO_SOURCE)
            if info and is_newer(info["version"], CURRENT_VERSION):
                found.put(info)

        threading.Thread(target=worker, daemon=True).start()
        self.after(1000, self._poll_update, found)

    def _poll_update(self, found, tries=10):
        try:
            info = found.get_nowait()
        except queue.Empty:
            if tries:
                self.after(1000, self._poll_update, found, tries - 1)
            return
        if messagebox.askyesno(
                "업데이트 안내",
                f"새 버전이 있습니다.\n\n현재 버전: {CURRENT_VERSION}\n최신 버전: {info['version']}\n\n"
                f"{str(info.get('notes', ''))}\n\n지금 다운로드 페이지를 여시겠습니까?", parent=self):
            webbrowser.open(info["download_url"])

    # ───────────────────────── 처리 ─────────────────────────
    def start(self, paths=None):
        if self.running:
            return
        paths = list(paths or self.files)
        if not paths:
            messagebox.showinfo("안내", "먼저 파일을 추가하세요.", parent=self)
            return
        settings = self.collect_settings()
        if not valid_suffix(settings.suffix):
            messagebox.showwarning("파일 이름", '파일 이름에 \\ / : * ? " < > | 는 쓸 수 없습니다.',
                                   parent=self)
            return
        out_dir = settings.out_dir or os.path.join(os.path.dirname(paths[0]), OUT_FOLDER_NAME)
        out_dir = os.path.normpath(out_dir)
        self.out_dir.set(out_dir)
        self._save()
        self.running = True
        self.start_button.configure(state="disabled")
        for button in self.file_buttons:
            button.configure(state="disabled")
        self.progress.set(0)
        self.messages = queue.Queue()
        options = copy.deepcopy(settings.options)  # 처리 중에 화면에서 바꿔도 영향 없게

        def review(path, document, detections):
            done, answer = threading.Event(), []
            self.messages.put(("review", (path, document, detections, answer, done)))
            done.wait()
            return answer[0]

        def page_review(path, views):
            done, answer = threading.Event(), []
            self.messages.put(("scan_review", (path, views, answer, done)))
            done.wait()
            return answer[0]

        def worker():
            try:
                results, replacer = process_files(
                    paths, options, out_dir, settings.suffix or "",
                    progress=lambda *a: self.messages.put(("progress", a)),
                    review=review if settings.review else None,
                    page_review=page_review,    # 스캔 쪽 확인은 설정과 상관없이 항상 합니다.
                    ocr_progress=lambda *a: self.messages.put(("ocr", a)))
                report = ""
                if settings.report and any(r.output for r in results):
                    report = write_report(results, out_dir)
                self.messages.put(("done", (results, replacer, report, None)))
            except Exception as error:
                self.messages.put(("done", ([], None, "", type(error).__name__)))

        threading.Thread(target=worker, daemon=True).start()
        self.after(50, self._poll)

    def _poll(self):
        """작업 스레드가 보낸 소식을 화면에 반영합니다."""
        while True:
            try:
                kind, data = self.messages.get_nowait()
            except queue.Empty:
                break
            if kind == "progress":
                self._show_progress(*data)
            elif kind == "review":
                self._open_review(*data)
            elif kind == "scan_review":
                self._open_scan_review(*data)
            elif kind == "ocr":
                path, done, total = data
                self.status.configure(
                    text=f"글자 인식 중 {done}/{total}쪽… {os.path.basename(path)}")
            elif kind == "done":
                self._finished(*data)
                return
        self.after(50, self._poll)

    def _show_progress(self, done, total, path, result):
        self.progress.set(done / total if total else 0)
        if result is None:
            self.status.configure(text=f"{done + 1}/{total} 처리 중… {os.path.basename(path)}")
            if self.tree.exists(path):
                self.tree.set(path, "status", "처리 중")
            return
        self.results[path] = result
        if self.tree.exists(path):
            found = f"{result.count}건" if result.output else ""
            if result.warnings:
                found = (found + " · " if found else "") + f"안내 {len(result.warnings)}"
            self.tree.set(path, "status", result.status)
            self.tree.set(path, "found", found)
            self.tree.item(path, tags=(result.status,))

    def _open_review(self, path, document, detections, answer, done):
        if not detections:
            answer.append(True)
            done.set()
            return

        def finish(result):
            self.review_window = None
            answer.append(result)
            done.set()

        self.review_window = ReviewWindow(self, path, document, detections, finish)
        if self.winfo_viewable():
            self.review_window.transient(self)
            self.review_window.after(150, self._grab_review)

    def _grab_review(self):
        if self.review_window is not None:
            self.review_window.grab_set()

    def _open_scan_review(self, path, views, answer, done):
        def finish(result):
            self.scan_review_window = None
            answer.append(result)
            done.set()

        self.status.configure(text=f"스캔 쪽 확인을 기다리는 중… {os.path.basename(path)}")
        try:
            self.scan_review_window = ScanReviewWindow(self, path, views, finish)
        except Exception:
            finish(None)        # 창을 못 만들면 그 파일은 저장하지 않습니다.
            raise
        if self.winfo_viewable():
            self.scan_review_window.transient(self)
            self.scan_review_window.after(150, self._grab_scan_review)

    def _grab_scan_review(self):
        if self.scan_review_window is not None:
            self.scan_review_window.grab_set()

    def _finished(self, results, replacer, report, error):
        self.running = False
        self.start_button.configure(state="normal")
        for button in self.file_buttons:
            button.configure(state="normal")
        if error:
            self.status.configure(text="처리 중 오류가 발생했습니다.")
            messagebox.showerror("오류", f"처리 중 오류가 발생했습니다. ({error})", parent=self)
            return
        saved = sum(bool(r.output) for r in results)
        failed = sum(r.status == FAILED for r in results)
        text = f"완료: {saved}개 저장" + (f", {failed}개 실패" if failed else "")
        self.status.configure(text=text + " — 결과 파일을 직접 확인한 뒤 배포하세요.")
        if self.mapping_var.get() and replacer and replacer.mapping():
            self._save_mapping(replacer)

    def _save_mapping(self, replacer):
        path = filedialog.asksaveasfilename(
            parent=self, title="대응표를 결과 파일과 다른 곳에 저장하세요",
            defaultextension=".xlsx", filetypes=[("엑셀", "*.xlsx")],
            initialfile="대응표_따로보관.xlsx")
        if not path:
            return
        out = os.path.normcase(os.path.abspath(self.out_dir.get()))
        if os.path.normcase(os.path.abspath(path)).startswith(out + os.sep):
            messagebox.showwarning("대응표", "결과 폴더 안에는 저장하지 않습니다. 다른 곳을 고르세요.",
                                   parent=self)
            return self._save_mapping(replacer)
        try:
            write_mapping(replacer.mapping(), path)
        except OSError:
            messagebox.showerror("대응표", "대응표를 저장하지 못했습니다.", parent=self)

    def _close(self):
        if self.running and not messagebox.askyesno(
                "종료", "처리 중입니다. 종료할까요?", parent=self):
            return
        self._save()
        self.destroy()


def main():
    try:
        ctk.ThemeManager.theme["CTkFont"]["family"] = FONT
    except (KeyError, AttributeError):
        pass
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    App().mainloop()


if __name__ == "__main__":
    main()

"""주 화면."""
import copy
import gc
import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

from core.job import BatchJob, list_review
from core.model import type_label
from core.pipeline import CANCELLED, FAILED, handler_class
from core.report import write_mapping, write_report
from core.settings import load_settings, save_settings, valid_suffix
from core.update import fetch_version_info, is_newer
from core.version import APP_NAME, VERSION, VERSION_INFO_SOURCE
from ui.dialogs import InfoWindow, WordsWindow, show_update
from ui.options_panel import BG, MUTED, OptionsPanel
from ui.scan_review import ScanReviewWindow

FONT = "Malgun Gothic"
OUT_FOLDER_NAME = "비식별화 결과"
CLOSE_TIMEOUT = 30_000      # 닫을 때 작업이 끝나기를 기다리는 시간(ms)
LIMIT_NOTICE = ("자동 탐지는 100%가 아닙니다.\n"
                "결과 파일을 직접 열어 확인한 뒤에 배포하세요.")


def default_config_path():
    """실행 파일 옆의 config.json. 쓸 수 없는 위치면 사용자 폴더를 씁니다."""
    here = sys.executable if getattr(sys, "frozen", False) else os.path.dirname(__file__)
    base = os.path.dirname(os.path.abspath(here))
    path = os.path.join(base, "config.json")
    if os.access(base, os.W_OK):
        return path
    return os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")),
                        "pii_masker", "config.json")


def open_folder(path):
    if os.path.isdir(path):
        os.startfile(path)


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
        self.job = None
        self.closing = False
        self.messages = queue.Queue()

        self.title(f"{APP_NAME} v{VERSION}")
        self.geometry("1180x760")
        self.minsize(1000, 640)
        self.configure(fg_color=BG)
        self.out_dir = tk.StringVar(self, self.settings.out_dir)
        self.suffix = tk.StringVar(self, self.settings.suffix)
        self._build_bottom()
        self.options_panel = OptionsPanel(self, self.settings, self._edit_words)
        self.options_panel.pack(side="right", fill="y", padx=(0, 12), pady=12)
        self._build_files()
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self._dropped)
        self.protocol("WM_DELETE_WINDOW", self._close)
        if startup:
            self.after(300, self._first_notice)
            self._check_update()

    # ───────────────────────── 화면 구성 ─────────────────────────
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
        ctk.CTkButton(row, text="프로그램 정보", width=100, height=38, fg_color="transparent",
                      text_color=MUTED, hover_color="#EAECF0",
                      command=lambda: InfoWindow(self)).pack(side="right", padx=(0, 10))
        self.start_button = ctk.CTkButton(
            row, text="비식별화 시작", width=170, height=38,
            font=ctk.CTkFont(size=15, weight="bold"), command=self.start)
        self.start_button.pack(side="right", padx=10)
        self.progress = ctk.CTkProgressBar(row, width=260)
        self.progress.set(0)
        self.progress.pack(side="left")
        self.status = ctk.CTkLabel(row, text="파일을 끌어다 놓으세요.", text_color=MUTED, anchor="w")
        self.status.pack(side="left", padx=12, fill="x", expand=True)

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
        if self.options_panel.instant_var.get() and len(self.files) > before:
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
        if result.candidates:
            lines.append(f"가리지 않은 후보 {result.candidates}개")
        if result.warnings:
            lines += ["", "[안내]"] + [f" · {w}" for w in result.warnings]
        if result.output:
            lines += ["", f"저장: {result.output}"]
        messagebox.showinfo(os.path.basename(row), "\n".join(lines), parent=self)

    # ───────────────────────── 설정 ─────────────────────────
    def collect_settings(self):
        self.options_panel.apply_to(self.settings)
        self.settings.out_dir = self.out_dir.get().strip()
        self.settings.suffix = self.suffix.get()
        return self.settings

    def _save(self):
        save_settings(self.collect_settings(), self.config_path)

    def _edit_words(self):
        WordsWindow(self, self.settings.options, self._save)

    def _browse(self):
        folder = filedialog.askdirectory(parent=self, title="저장 폴더")
        if folder:
            self.out_dir.set(os.path.normpath(folder))

    def _first_notice(self):
        if not self.settings.notice_shown:
            messagebox.showinfo("사용 전에 읽어 주세요", LIMIT_NOTICE, parent=self)
            self.settings.notice_shown = True
            self._save()

    def _check_update(self):
        found = queue.Queue()

        def worker():
            info = fetch_version_info(VERSION_INFO_SOURCE)
            if info and is_newer(info["version"], VERSION):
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
        show_update(self, info)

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
        self.start_button.configure(text="취소", command=self.cancel)
        for button in self.file_buttons:
            button.configure(state="disabled")
        self.progress.set(0)
        self.messages = queue.Queue()
        options = copy.deepcopy(settings.options)  # 처리 중에 화면에서 바꿔도 영향 없게

        def ask(reviews, number):
            return self._ask_worker("review", reviews, number)

        def page_review(path, views):
            return self._ask_worker("scan_review", path, views)

        messages = self.messages
        self.job = job = BatchJob(
            paths, options, out_dir, settings.suffix or "",
            progress=lambda *a: messages.put(("progress", a)),
            review=list_review(ask) if settings.review_first else None,
            page_review=page_review,    # 스캔 쪽 확인은 설정과 상관없이 항상 합니다.
            ocr_progress=lambda *a: messages.put(("ocr", a)))

        def worker():
            try:
                results, replacer = job.run()
                report = ""
                if settings.report and any(r.output for r in results):
                    report = write_report(results, out_dir)
                messages.put(("done", (results, replacer, report, None)))
            except Exception as error:
                messages.put(("done", ([], None, "", type(error).__name__)))

        # 닫은 창의 Tk 객체를 작업 스레드가 수거하면 Tcl 이 죽으므로,
        # 작업하는 동안에는 화면 스레드에서만 수거합니다. (_poll)
        gc.disable()
        self._polls = 0
        self._worker = threading.Thread(target=worker, daemon=True)
        self._worker.start()
        self.after(50, self._poll)

    def _ask_worker(self, kind, *data):
        """(작업 스레드) 화면에 묻고 답을 기다립니다."""
        done, answer = threading.Event(), []

        def reply(value):
            answer.append(value)
            done.set()

        self.messages.put((kind, (*data, reply)))
        done.wait()
        return answer[0]

    def cancel(self):
        if self.running:
            self.job.cancel()
            self.status.configure(text="취소하는 중…")

    def _poll(self):
        """작업 스레드가 보낸 소식을 화면에 반영합니다."""
        self._polls += 1
        if self._polls % 20 == 0:
            gc.collect()
        while True:
            try:
                kind, data = self.messages.get_nowait()
            except queue.Empty:
                break
            if kind == "progress":
                self._show_progress(*data)
            elif kind == "review":
                if self.closing:
                    data[-1](False)
                else:
                    self._ask_review(*data)
            elif kind == "scan_review":
                if self.closing:
                    data[-1](None)
                else:
                    self._open_scan_review(*data)
            elif kind == "ocr":
                path, done, total = data
                self.status.configure(
                    text=f"글자 인식 중 {done}/{total}쪽… {os.path.basename(path)}")
            elif kind == "done":
                self._worker.join()     # 스레드가 끝난 뒤에 자동 수거를 다시 켭니다.
                gc.collect()
                gc.enable()
                if self.closing:
                    self.running = False
                    self.destroy()
                else:
                    self._finished(*data)
                return
        self.after(50, self._poll)

    def _show_progress(self, stage, done, total, path, result):
        verb = "찾는" if stage == "find" else "저장"
        self.progress.set(done / total if total else 0)
        if result is None:
            busy = self.job is not None and self.job.cancelled
            if not busy:
                self.status.configure(
                    text=f"{verb} 중 {done + 1}/{total} … {os.path.basename(path)}")
            if self.tree.exists(path):
                self.tree.set(path, "status", f"{verb} 중")
            return
        self.results[path] = result
        if self.tree.exists(path):
            found = f"{result.count}건" if result.output else ""
            if result.candidates:
                found += f" · 후보 {result.candidates}"
            if result.warnings:
                found = (found + " · " if found else "") + f"안내 {len(result.warnings)}"
            self.tree.set(path, "status", result.status)
            self.tree.set(path, "found", found)
            self.tree.item(path, tags=(result.status,))

    def _ask_review(self, reviews, number, answer):
        from ui.review_window import ReviewWindow

        def finish(result):
            self.review_window = None
            answer(result)

        self.status.configure(text="검토를 기다리는 중…")
        try:
            self.review_window = ReviewWindow(self, reviews, number, finish)
        except Exception:
            # 창을 못 만들면 저장하지 않습니다. 다시 던지면 _poll 이 멈춥니다.
            self.report_callback_exception(*sys.exc_info())
            finish(False)
            return
        if self.winfo_viewable():
            self.review_window.transient(self)
            self.review_window.after(150, self._grab_review)

    def _grab_review(self):
        if self.review_window is not None:
            self.review_window.grab_set()

    def _open_scan_review(self, path, views, answer):
        def finish(result):
            self.scan_review_window = None
            answer(result)

        self.status.configure(text=f"스캔 쪽 확인을 기다리는 중… {os.path.basename(path)}")
        try:
            self.scan_review_window = ScanReviewWindow(self, path, views, finish)
        except Exception:
            self.report_callback_exception(*sys.exc_info())
            finish(None)        # 창을 못 만들면 그 파일은 저장하지 않습니다.
            return
        if self.winfo_viewable():
            self.scan_review_window.transient(self)
            self.scan_review_window.after(150, self._grab_scan_review)

    def _grab_scan_review(self):
        if self.scan_review_window is not None:
            self.scan_review_window.grab_set()

    def _finished(self, results, replacer, report, error):
        self.running = False
        self.start_button.configure(text="비식별화 시작", command=self.start)
        for button in self.file_buttons:
            button.configure(state="normal")
        if error:
            self.status.configure(text="처리 중 오류가 발생했습니다.")
            messagebox.showerror("오류", f"처리 중 오류가 발생했습니다. ({error})", parent=self)
            return
        saved = sum(bool(r.output) for r in results)
        failed = sum(r.status == FAILED for r in results)
        cancelled = sum(r.status == CANCELLED for r in results)
        text = (f"취소됨: {saved}개 저장" if cancelled else f"완료: {saved}개 저장") \
            + (f", {failed}개 실패" if failed else "")
        self.status.configure(text=text + " — 결과 파일을 직접 확인한 뒤 배포하세요.")
        if self.options_panel.mapping_var.get() and replacer and replacer.mapping():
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
        if self.closing:
            return
        if self.running:
            if not messagebox.askyesno("종료", "처리 중입니다. 종료할까요?", parent=self):
                return
        self._save()
        if not self.running:        # 묻는 동안 끝났을 수 있습니다.
            self.destroy()
            return
        self.closing = True
        self.job.cancel()
        if self.review_window is not None:
            self.review_window.finish_now(False)
        if self.scan_review_window is not None:
            self.scan_review_window.cancel()
        self.withdraw()
        self.after(CLOSE_TIMEOUT, self.destroy)     # 작업이 끝나지 않아도 종료합니다.

"""주 화면."""
import copy
import gc
import os
import queue
import shutil
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import customtkinter as ctk
from tkinterdnd2 import DND_FILES, TkinterDnD

from core.job import BatchJob, list_review
from core.model import type_label
from core.pipeline import CANCELLED, FAILED, handler_class
from core.replacer import Replacer, is_masked
from core.report import read_mapping, write_mapping, write_report
from core.restore import RESTORED, RestoreJob
from core.settings import load_settings, save_settings, valid_suffix
from core.version import APP_NAME, VERSION, resource_path
from ui import theme
from ui.dialogs import InfoWindow, WordsWindow
from ui.options_panel import OptionsPanel
from ui.scan_review import ScanReviewWindow

OUT_FOLDER_NAME = "Moon 가명화 결과"
CLOSE_TIMEOUT = 30_000      # 닫을 때 작업이 끝나기를 기다리는 시간(ms)
LIMIT_NOTICE = ("자동 탐지는 100%가 아닙니다.\n"
                "결과 파일을 직접 열어 확인한 뒤에 배포하세요.\n\n"
                "가명으로 바꾼 문서도 개인정보일 수 있습니다.\n"
                "밖으로 내보내기 전에 소속 기관의 기준을 확인하세요.")


def default_config_path():
    """실행 파일 옆의 config.json. 쓸 수 없는 위치면 사용자 폴더를 씁니다."""
    here = sys.executable if getattr(sys, "frozen", False) else os.path.dirname(__file__)
    base = os.path.dirname(os.path.abspath(here))
    if _writable(base):
        return os.path.join(base, "config.json")
    root = os.environ.get("APPDATA", os.path.expanduser("~"))
    new = os.path.join(root, "moon_pseudonym", "config.json")
    old = os.path.join(root, "pii_masker", "config.json")
    if os.path.exists(new) or not os.path.exists(old):
        return new
    # 3.0.0까지의 설정을 복사한다(지우지 않는다). 다 복사한 뒤 이름을 바꾸므로 반쪽 파일은 쓰이지 않는다.
    try:
        os.makedirs(os.path.dirname(new), exist_ok=True)
        shutil.copyfile(old, new + ".tmp")
        os.replace(new + ".tmp", new)
    except OSError:
        return old
    return new


def _writable(folder):
    """실제로 파일을 만들어 확인합니다. 스토어 설치 폴더는 os.access 로는 쓸 수 있는 것처럼 보입니다."""
    probe = os.path.join(folder, f".write_test_{os.getpid()}")
    try:
        with open(probe, "x"):
            pass
        os.remove(probe)
    except OSError:
        return False
    return True


def open_folder(path):
    if os.path.isdir(path):
        os.startfile(path)


class App(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self, config_path=None, startup=True):
        """startup=False 이면 처음 안내를 띄우지 않습니다. (시험용)"""
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        self.config_path = config_path or default_config_path()
        self.settings = load_settings(self.config_path)
        theme.set_mode(self.settings.appearance)
        self.files = []
        self.results = {}
        self.running = False
        self.review_window = None
        self.scan_review_window = None
        self.job = None
        self.closing = False
        self.mapping_entries = []       # 불러온 대응표. 설정 파일에는 적지 않습니다.
        self.messages = queue.Queue()

        self.title(f"{APP_NAME} v{VERSION}")
        ico = resource_path("moon_pseudonym.ico")
        self.iconbitmap(default=ico)   # 창 클래스 아이콘. 없으면 작업 표시줄에 Tk 깃털이 남습니다.
        self.after(500, self.iconbitmap, ico)   # 창이 뜬 뒤 WM_SETICON을 다시 보내야 작업 표시줄이 새로 읽습니다.
        self.geometry("1180x760")
        self.minsize(1000, 640)
        self.out_dir = tk.StringVar(self, self.settings.out_dir)
        self.suffix = tk.StringVar(self, self.settings.suffix)
        self._build_bottom()
        self.options_panel = OptionsPanel(self, self.settings, self._edit_words, self.load_mapping,
                                          self.clear_mapping, self.restore)
        self.options_panel.pack(side="right", fill="y", padx=(0, 10), pady=(16, 10))
        self._build_files()
        ctk.AppearanceModeTracker.add(self._restyle, self)
        self._restyle()
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self._dropped)
        self.protocol("WM_DELETE_WINDOW", self._close)
        if startup:
            self.after(300, self._first_notice)

    # ───────────────────────── 화면 구성 ─────────────────────────
    def _build_bottom(self):
        bottom = ctk.CTkFrame(self)
        bottom.pack(side="bottom", fill="x")
        line = tk.Frame(bottom, height=1)
        theme.paint(line, bg=theme.LINE)
        line.pack(fill="x")
        row = ctk.CTkFrame(bottom)
        row.pack(fill="x", padx=16, pady=(12, 4))
        ctk.CTkLabel(row, text="저장 폴더", font=theme.font(13, "bold")).pack(side="left")
        ctk.CTkEntry(row, textvariable=self.out_dir).pack(side="left", fill="x", expand=True, padx=8)
        self.browse_button = ctk.CTkButton(row, text="찾기", width=56, command=self._browse)
        self.browse_button.pack(side="left")
        ctk.CTkLabel(row, text="파일 이름: 원본이름 +").pack(side="left", padx=(16, 6))
        ctk.CTkEntry(row, textvariable=self.suffix, width=110).pack(side="left")

        row = ctk.CTkFrame(bottom)
        row.pack(fill="x", padx=16, pady=(6, 16))
        # 오른쪽 단추를 먼저 넣어 긴 상태 글이 밀어내지 않게 합니다.
        self.start_button = theme.PrimaryButton(row, text="시작", width=150, command=self.start)
        self.start_button.pack(side="right")
        self.open_button = ctk.CTkButton(row, text="폴더 열기", width=90, height=theme.PRIMARY_H,
                                         command=lambda: open_folder(self.out_dir.get()))
        self.open_button.pack(side="right", padx=10)
        theme.link_button(row, "프로그램 정보", lambda: InfoWindow(self),
                          text_color=theme.SUB).pack(side="right")
        self.btn_mode = theme.ModeButton(row, self.settings.appearance, command=self.set_appearance)
        self.btn_mode.pack(side="left", padx=(0, 10))
        self.progress = ctk.CTkProgressBar(row, width=200, height=10)
        self.progress.set(0)
        self.progress.pack(side="left")
        self.status = ctk.CTkLabel(row, text="", width=1, font=theme.font(12), text_color=theme.SUB,
                                   anchor="w", justify="left")
        self.status.pack(side="left", padx=(12, 8), fill="x", expand=True)
        self._status_font = theme.font(12)
        self.status.bind("<Configure>", lambda e: self._show_status())
        self.set_status("파일을 끌어다 놓으세요.")

    def set_status(self, text):
        """상태 글을 두 줄 안으로 보입니다. 넘치면 가운데를 줄입니다."""
        self._status_text = text
        self._show_status()

    def _show_status(self):
        width = self.status.winfo_width() / ctk.ScalingTracker.get_widget_scaling(self) - 8
        text = self._status_text
        if width > 40:      # 화면에 놓이기 전에는 그대로 둡니다.
            text = theme.clip(text, self._status_font.measure, int(width))
        if text != self.status.cget("text"):
            self.status.configure(text=text)

    def _build_files(self):
        left = ctk.CTkFrame(self)
        left.pack(side="left", fill="both", expand=True, padx=(16, 12), pady=(16, 10))
        bar = ctk.CTkFrame(left)
        bar.pack(side="bottom", fill="x", pady=(8, 0))
        self.file_buttons = []
        for text, width, command in (("파일 추가", 82, self._choose), ("삭제", 52, self.remove_selected),
                                     ("목록 비우기", 94, self.clear_files)):
            button = ctk.CTkButton(bar, text=text, width=width, command=command)
            button.pack(side="left", padx=(0, 6))
            self.file_buttons.append(button)
        ctk.CTkLabel(bar, text="줄을 두 번 누르면 안내를 볼 수 있습니다.", text_color=theme.SUB,
                     font=theme.font(12)).pack(side="right")

        self.table_border = tk.Frame(left)
        theme.paint(self.table_border, bg=theme.LINE)
        self.table_border.pack(fill="both", expand=True)
        frame = ctk.CTkFrame(self.table_border, bg_color=theme.BG)
        frame.pack(fill="both", expand=True, padx=1, pady=1)
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        columns = (("file", "파일명", 280), ("format", "형식", 70),
                   ("status", "상태", 90), ("found", "탐지", 170))
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings")
        for key, title_, width in columns:
            anchor = "w" if key in ("file", "found") else "center"
            self.tree.heading(key, text=title_, anchor=anchor)
            self.tree.column(key, width=int(width * scale), anchor=anchor)
        scroll = ctk.CTkScrollbar(frame, orientation="vertical", command=self.tree.yview, height=100)
        self.tree.pack(side="left", fill="both", expand=True)
        theme.auto_scroll(self.tree, scroll)
        self.hint = ctk.CTkLabel(self.tree, text="여기에 파일을 끌어다 놓으세요\n(xlsx · xlsm · hwpx · pdf)",
                                 text_color=theme.SUB, fg_color=theme.BG, bg_color=theme.BG,
                                 font=theme.font(16))
        self.hint.place(relx=0.5, rely=0.45, anchor="center")
        self.tree.bind("<Delete>", lambda e: self.remove_selected())
        self.tree.bind("<Double-1>", self._show_detail)

    # ───────────────────────── 화면 밝기 ─────────────────────────
    def _restyle(self, _mode=None):
        """ttk 표는 화면 밝기를 스스로 따라가지 않으므로 다시 칠합니다."""
        theme.style_table(self, row_height=28)
        self.tree.tag_configure(FAILED, foreground=theme.pick(theme.ERROR))

    def set_appearance(self, mode):
        self.settings.appearance = mode
        self._save()

    def destroy(self):
        ctk.AppearanceModeTracker.remove(self._restyle)
        super().destroy()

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
        self.set_status("파일을 끌어다 놓으세요.")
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
        self._running_buttons(True)
        self.progress.set(0)
        self.messages = queue.Queue()
        options = copy.deepcopy(settings.options)  # 처리 중에 화면에서 바꿔도 영향 없게

        def ask(reviews, number):
            return self._ask_worker("review", reviews, number)

        def page_review(path, views):
            return self._ask_worker("scan_review", path, views)

        messages = self.messages
        replacer = Replacer(options)
        replacer.load(self.mapping_entries)
        self.job = job = BatchJob(
            paths, options, out_dir, settings.suffix or "", replacer=replacer,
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

        self._start_worker(worker)

    def _start_worker(self, worker):
        # 닫은 창의 Tk 객체를 작업 스레드가 수거하면 Tcl 이 죽으므로,
        # 작업하는 동안에는 화면 스레드에서만 수거합니다. (_poll)
        gc.disable()
        self._polls = 0
        self._worker = threading.Thread(target=worker, daemon=True)
        self._worker.start()
        self.after(50, self._poll)

    # ───────────────────────── 대응표 ─────────────────────────
    def load_mapping(self, path=None):
        path = path or filedialog.askopenfilename(
            parent=self, title="이전 대응표 불러오기", filetypes=[("엑셀", "*.xlsx")])
        if not path:
            return
        try:
            entries = read_mapping(path)
        except ValueError:
            messagebox.showerror("대응표", "대응표가 아니거나 읽을 수 없는 파일입니다.", parent=self)
            return
        self.mapping_entries = entries
        self.options_panel.show_mapping(f"{os.path.basename(path)} · {sum(not is_masked(e[2]) for e in entries)}건")

    def clear_mapping(self):
        if not self.running:
            self.mapping_entries = []
            self.options_panel.show_mapping("")

    def restore(self):
        """목록의 가명 문서를 대응표로 되돌립니다."""
        if self.running:
            return
        if not self.files:
            messagebox.showinfo("안내", "먼저 되돌릴 가명 문서를 추가하세요.", parent=self)
            return
        if not self.mapping_entries:
            self.load_mapping()
        if not self.mapping_entries or not messagebox.askyesno(
                "원문으로 되돌리기", f"목록의 파일 {len(self.files)}개를 대응표로 되돌립니다.\n"
                "결과 파일에는 실제 개인정보가 들어갑니다. 계속할까요?", icon="warning", parent=self):
            return
        settings = self.collect_settings()
        out_dir = os.path.normpath(
            settings.out_dir or os.path.join(os.path.dirname(self.files[0]), OUT_FOLDER_NAME))
        self.out_dir.set(out_dir)
        self.running = True
        self._running_buttons(True)
        self.progress.set(0)
        self.messages = messages = queue.Queue()
        self.job = job = RestoreJob(self.files, self.mapping_entries,
                                    copy.deepcopy(settings.options), out_dir)

        def worker():
            try:
                results, skipped = job.run(lambda *a: messages.put(("progress", a)))
                messages.put(("restored", (results, skipped)))
            except Exception as error:
                messages.put(("done", ([], None, "", type(error).__name__)))

        self._start_worker(worker)

    def _restored(self, results, skipped):
        saved = sum(r.status == RESTORED for r in results)
        text = f"{'취소됨' if self.job.cancelled else '되돌림'}: {saved}개 저장"
        if saved < len(results):
            text += f", {len(results) - saved}개는 줄을 두 번 눌러 확인하세요"
        self.set_status(text + ". 결과 파일에는 실제 개인정보가 있습니다.")
        if skipped:
            messagebox.showinfo("원문으로 되돌리기",
                                f"되돌리지 못하는 값이 대응표에 {skipped}개 있습니다.", parent=self)

    def _running_buttons(self, running):
        """처리 중에는 [시작]을 보통 모양의 [취소]로 바꾸고 파일 단추를 잠급니다."""
        if running:
            self.start_button.configure(text="취소", command=self.cancel, fg_color=theme.BG,
                                        hover_color=theme.HOVER, text_color=theme.TEXT, border_width=1)
        else:
            self.start_button.configure(text="시작", command=self.start, fg_color=theme.ACCENT,
                                        hover_color=theme.ACCENT_HOVER, text_color=theme.WHITE, border_width=0)
        panel = self.options_panel
        for button in (*self.file_buttons, panel.load_button, panel.clear_button,
                       panel.restore_button):
            button.configure(state="disabled" if running else "normal")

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
            self.set_status("취소하는 중…")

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
                self.set_status(f"글자 인식 중 {done}/{total}쪽… {os.path.basename(path)}")
            elif kind in ("done", "restored"):
                self._worker.join()     # 스레드가 끝난 뒤에 자동 수거를 다시 켭니다.
                gc.collect()
                gc.enable()
                if self.closing:
                    self.running = False
                    self.destroy()
                elif kind == "restored":
                    self.running = False
                    self._running_buttons(False)
                    self._restored(*data)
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
                self.set_status(f"{verb} 중 {done + 1}/{total} … {os.path.basename(path)}")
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

        self.set_status("검토를 기다리는 중…")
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

        self.set_status(f"스캔 쪽 확인을 기다리는 중… {os.path.basename(path)}")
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
        self._running_buttons(False)
        if error:
            self.set_status("처리 중 오류가 발생했습니다.")
            messagebox.showerror("오류", f"처리 중 오류가 발생했습니다. ({error})", parent=self)
            return
        saved = sum(bool(r.output) for r in results)
        failed = sum(r.status == FAILED for r in results)
        cancelled = sum(r.status == CANCELLED for r in results)
        text = (f"취소됨: {saved}개 저장" if cancelled else f"완료: {saved}개 저장") \
            + (f", {failed}개 실패" if failed else "")
        self.set_status(text + " — 결과 파일을 직접 확인한 뒤 배포하세요.")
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

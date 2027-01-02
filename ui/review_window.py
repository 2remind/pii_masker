"""검토 창: 여러 파일의 후보를 한 창에서 확인합니다."""
import os
import tkinter as tk
from collections import Counter
from tkinter import messagebox, ttk

import customtkinter as ctk

from core.model import type_label
from core.normalize import compact
from core.review import AUTO, MAYBE, ORG
from core.version import resource_path
from ui import theme

ZONES = ((MAYBE, "확인 필요", True), (AUTO, "자동으로 바꿈", True),
         (ORG, "남기기로 한 기관 정보", False))      # (구역, 제목, 처음에 펼침)
MARKS = {True: "☑", False: "☐", None: "◪"}
PARTIAL_NOTICE = "일부만 가리면 수식·숨은 위치의 같은 값은 남습니다."
SCAN_MESSAGE = "스캔 쪽은 다음 단계에서 쪽 그림으로 확인합니다."
NOTHING = "찾은 개인정보가 없습니다. 파일을 직접 확인하세요."
PDF_NOTICE = "PDF는 가리기만 합니다."
SAME_VALUE = "이미 다른 값의 가명입니다. 다른 값을 적으세요."
IN_TEXT = "문서에 이미 있는 글자입니다. 원문으로 되돌릴 때 그 글자도 함께 바뀔 수 있습니다."
REAL_VALUE = "문서에 있는 실제 값입니다. 다른 값을 적으세요."


def _names(reviews):
    """파일 목록에 보일 이름. 이름이 같으면 폴더 이름을 붙입니다."""
    paths = [r.job.result.path for r in reviews]
    count = Counter(os.path.basename(p) for p in paths)
    return [os.path.basename(p) if count[os.path.basename(p)] == 1
            else f"{os.path.basename(p)} — {os.path.basename(os.path.dirname(p))}"
            for p in paths]


class ReviewWindow(ctk.CTkToplevel):
    """finish(True: 선택대로 저장 / False: 그만두기)."""

    def __init__(self, parent, reviews, number, finish):
        super().__init__(parent)
        self.title("검토" + (f" ({number}번째 묶음)" if number else ""))
        self.iconbitmap(resource_path("moon_pseudonym.ico"))   # 안 정하면 CustomTkinter 기본 아이콘이 뜹니다.
        self.geometry("1100x680")
        self.minsize(900, 520)
        self.reviews = reviews
        self.finish = finish
        self.names = _names(reviews)
        self.current = None
        self.rows = {}              # 줄 -> (묶음, 자리 또는 None)
        self.editor = None          # (입력 칸, 묶음)
        self.reveal = tk.BooleanVar(self, False)
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self._build()
        for index, review in enumerate(reviews):
            self.files.insert("", "end", iid=str(index), text=self.names[index],
                              values=(review.label,))
        first = next((i for i, r in enumerate(reviews) if r.zone(MAYBE)),
                     next((i for i, r in enumerate(reviews) if r.groups), 0))
        self.select_file(first)

    # ───────────────────────── 화면 구성 ─────────────────────────
    def _build(self):
        scale = ctk.ScalingTracker.get_widget_scaling(self)
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=14, pady=10)
        self.skip_button = ctk.CTkButton(bar, text="이 파일 건너뛰기", width=150, command=self.skip_file)
        self.skip_button.pack(side="left")
        self.visited_label = ctk.CTkLabel(bar, text="")
        self.visited_label.pack(side="left", padx=12)
        self.save_button = theme.PrimaryButton(bar, text="선택대로 저장", width=150, command=self.accept)
        self.save_button.pack(side="right", padx=4)
        ctk.CTkButton(bar, text="그만두기", width=100, height=theme.PRIMARY_H,
                      command=self.cancel).pack(side="right", padx=4)
        self.notice = ctk.CTkLabel(self, text="", anchor="w", text_color=("#B54708", "#f5a524"))
        self.notice.pack(side="bottom", fill="x", padx=14)

        left = ctk.CTkFrame(self, fg_color="transparent")
        left.pack(side="left", fill="y", padx=(14, 6), pady=(10, 0))
        self.files = ttk.Treeview(self._bordered(left), columns=("state",), selectmode="browse")
        self.files.heading("#0", text="파일")
        self.files.heading("state", text="상태")
        self.files.column("#0", width=int(180 * scale))
        self.files.column("state", width=int(70 * scale), anchor="center", stretch=False)
        self.files.pack(fill="both", expand=True)
        self.files.bind("<<TreeviewSelect>>", self._file_picked)

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.pack(side="left", fill="both", expand=True, padx=(6, 14), pady=(10, 0))
        top = ctk.CTkFrame(right, fg_color="transparent")
        top.pack(fill="x")
        self.file_label = ctk.CTkLabel(top, text="", anchor="w",
                                       font=theme.font(14, "bold"))
        self.file_label.pack(side="left", fill="x", expand=True)
        ctk.CTkCheckBox(top, text="원문 보기", variable=self.reveal, command=self._fill,
                        **theme.CHECK).pack(side="right")
        self.message = ctk.CTkLabel(right, text="", anchor="w", text_color=theme.SUB)
        self.message.pack(fill="x")

        frame = self._bordered(right)
        self.tree = ttk.Treeview(frame, columns=("new", "type", "count", "context"),
                                 selectmode="browse")
        for key, title, width, stretch in (("#0", "찾은 값", 200, False), ("new", "바꿀 값", 180, False),
                                           ("type", "유형", 100, False),
                                           ("count", "곳", 60, False),
                                           ("context", "주변 글자", 220, True)):
            self.tree.heading(key, text=title)
            self.tree.column(key, width=int(width * scale), stretch=stretch,
                             anchor="center" if key == "count" else "w")
        scroll = ctk.CTkScrollbar(frame, orientation="vertical", command=self._scroll, height=100)
        self.tree.pack(side="left", fill="both", expand=True)
        theme.auto_scroll(self.tree, scroll)
        self.tree.bind("<ButtonRelease-1>", self._clicked)
        self.tree.bind("<space>", self._space)
        self.tree.bind("<MouseWheel>", lambda e: self._leave_edit())
        self.tree.bind("<Configure>", lambda e: self._leave_edit())
        self.tree.bind("<F2>", lambda e: self.edit(self.tree.focus()))
        self.tree.bind("<<TreeviewOpen>>", lambda e: self.expand(self.tree.focus()))
        ctk.CTkLabel(right, text="줄을 누르면 바꿀지 정합니다. ☑ 바꿈 · ☐ 남김      바꿀 값 칸을 누르거나 F2를 누르면 고칩니다.",
                     anchor="w", text_color=theme.SUB, font=theme.font(12)).pack(fill="x")

    def _bordered(self, master):
        """1px 테두리 안의 틀. 표와 스크롤바를 담습니다."""
        border = tk.Frame(master)
        theme.paint(border, bg=theme.LINE)
        border.pack(fill="both", expand=True)
        inner = ctk.CTkFrame(border, bg_color=theme.BG)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        return inner

    # ───────────────────────── 파일 ─────────────────────────
    def _file_picked(self, event):
        picked = self.files.selection()
        if picked and int(picked[0]) != self.current:
            self.select_file(int(picked[0]))

    def select_file(self, index):
        if not self.commit_edit():
            self.files.selection_set(str(self.current))
            return
        self.current = index
        review = self.reviews[index]
        review.visited = True
        if self.files.selection() != (str(index),):
            self.files.selection_set(str(index))
        self.files.see(str(index))
        self.file_label.configure(text=self.names[index])
        self._fill()
        self._update_bar()

    def skip_file(self):
        review = self.reviews[self.current]
        review.job.skipped = not review.job.skipped
        self.files.set(str(self.current), "state", review.label)
        self._update_bar()

    def _update_bar(self):
        visited = sum(r.visited for r in self.reviews)
        self.visited_label.configure(text=f"확인한 파일 {visited}/{len(self.reviews)}")
        skipped = self.reviews[self.current].job.skipped
        self.skip_button.configure(text="건너뛰기 취소" if skipped else "이 파일 건너뛰기")

    # ───────────────────────── 목록 ─────────────────────────
    def _fill(self):
        self.commit_edit()
        review = self.reviews[self.current]
        self.tree.delete(*self.tree.get_children())
        self.rows = {}
        reveal = self.reveal.get()
        number = 0
        for zone, title, opened in ZONES:
            groups = review.zone(zone)
            if not groups:
                continue
            parent = f"z:{zone}"
            self.tree.insert("", "end", iid=parent, open=opened,
                             text=f"{title} {len(groups)}")
            for group in groups:
                row = f"g{number}"
                number += 1
                self.rows[row] = (group, None)
                self.tree.insert(parent, "end", iid=row, values=(
                    review.new_text(group), type_label(group.type), f"{group.count}곳",
                    review.context_text(group.spots[0], reveal)))
                self.tree.insert(row, "end", iid=row + "+")     # 펼칠 때 채웁니다.
        empty = ""
        if not review.groups and review.job.handler is not None:
            empty = SCAN_MESSAGE if review.job.detections else NOTHING     # 건너뛰어도 같음
        self.message.configure(text=empty)
        self._mark()

    def expand(self, row):
        """묶음 줄 아래에 자리 줄을 만듭니다."""
        if row not in self.rows or not self.tree.exists(row + "+"):
            return
        review = self.reviews[self.current]
        group = self.rows[row][0]
        self.tree.delete(row + "+")
        for index, spot in enumerate(group.spots):
            child = f"{row}s{index}"
            self.rows[child] = (group, spot)
            self.tree.insert(row, "end", iid=child, values=(
                "", "", f"{len(spot.places)}곳", review.context_text(spot, self.reveal.get())))
        self._mark()

    def _mark(self):
        """줄 앞의 표시와 안내를 지금 선택에 맞춥니다."""
        review = self.reviews[self.current]
        reveal = self.reveal.get()
        for row, (group, spot) in self.rows.items():
            if spot is None:
                self.tree.item(row, text=f"{MARKS[group.state]} {review.value_text(group, reveal)}")
            else:
                places = ", ".join(spot.places[:8]) + (" …" if len(spot.places) > 8 else "")
                self.tree.item(row, text=f"{MARKS[spot.detection.selected]} {places}")
        for zone, _, _ in ZONES:
            row = f"z:{zone}"
            if self.tree.exists(row):
                on = all(g.state is True for g in review.zone(zone))
                self.tree.set(row, "context", "[모두 해제]" if on else "[모두 선택]")
        partial = any(group.state is None for group in review.groups)
        self.notice.configure(text=PARTIAL_NOTICE if partial else "")

    # ───────────────────────── 선택 ─────────────────────────
    def toggle(self, row):
        if row.startswith("z:"):
            zone = row[2:]
            groups = self.reviews[self.current].zone(zone)
            self.set_zone(zone, not all(g.state is True for g in groups))
            return
        if row not in self.rows:
            return
        group, spot = self.rows[row]
        if spot is None:
            group.set(group.state is not True)      # 일부만 켜져 있으면 모두 켭니다.
        else:
            spot.detection.selected = not spot.detection.selected
        self._mark()

    def set_zone(self, zone, on):
        for group in self.reviews[self.current].zone(zone):
            group.set(on)
        self._mark()

    def _clicked(self, event):
        if "indicator" in self.tree.identify_element(event.x, event.y):
            return
        if self.tree.identify_region(event.x, event.y) not in ("tree", "cell"):
            return
        row = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)
        if row.startswith("z:") and column != "#4":
            return
        if column == "#1" and row in self.rows and self.rows[row][1] is None:
            self.edit(row)
        elif row:
            self.toggle(row)

    def _space(self, event):
        self.toggle(self.tree.focus())
        return "break"

    # ───────────────────────── 바꿀 값 고치기 ─────────────────────────
    def edit(self, row):
        """바꿀 값 칸 위에 입력 칸을 놓습니다."""
        if not self.commit_edit() or row not in self.rows or self.rows[row][1] is not None:
            return
        review = self.reviews[self.current]
        if not review.can_edit():
            self.notice.configure(text=PDF_NOTICE)
            return
        self.tree.see(row)
        box = self.tree.bbox(row, "new")
        if not box:
            return
        entry = ttk.Entry(self.tree)
        entry.insert(0, self.tree.set(row, "new"))
        entry.select_range(0, "end")
        entry.place(x=box[0], y=box[1], width=box[2], height=box[3])
        entry.bind("<Return>", lambda e: self.commit_edit())
        entry.bind("<FocusOut>", lambda e: self.commit_edit())
        entry.bind("<Escape>", lambda e: self.cancel_edit())
        self.editor = entry, self.rows[row][0]
        entry.focus_set()

    def cancel_edit(self):
        if self.editor:
            entry, self.editor = self.editor[0], None
            entry.destroy()

    def _leave_edit(self):
        """목록이 움직이면 입력 칸을 닫습니다. 받을 수 없는 값은 버립니다."""
        if not self.commit_edit():
            self.cancel_edit()

    def _scroll(self, *args):
        self._leave_edit()
        self.tree.yview(*args)

    def _refusal(self, group, text):
        """적은 값을 받을 수 없는 까닭. 받을 수 있으면 빈 글자."""
        typed = compact(text)
        for review in self.reviews:
            for other in review.groups:
                value = compact(other.value)
                if len(value) > 1 and value in typed:
                    return REAL_VALUE
                if value != compact(group.value) and review.can_edit() \
                        and typed and compact(review.new_text(other)) == typed:
                    return SAME_VALUE
        return ""

    def commit_edit(self):
        """적은 값을 반영합니다. 받을 수 없으면 입력 칸을 그대로 두고 False."""
        if not self.editor:
            return True
        (entry, group), review = self.editor, self.reviews[self.current]
        text = entry.get().strip()
        if text == review.new_text(group):
            self.cancel_edit()
            return True
        refusal = self._refusal(group, text)
        if refusal:
            self.notice.configure(text=refusal)
            return False
        self.cancel_edit()
        review.override(group, text)
        self._mark()
        for row, (other, spot) in self.rows.items():
            if spot is None:
                self.tree.set(row, "new", review.new_text(other))
        if text and any(text in unit.text for r in self.reviews if r.job.document
                        for unit in r.job.document.units.values()):
            self.notice.configure(text=IN_TEXT)
        return True

    # ───────────────────────── 마침 ─────────────────────────
    def accept(self):
        if not self.commit_edit():
            return
        unseen = [[g for g in r.zone(MAYBE) if g.state is not True]
                  for r in self.reviews if not r.visited and not r.job.skipped]
        unseen = [groups for groups in unseen if groups]
        if unseen and not messagebox.askyesno(
                "확인", f"확인하지 않은 파일 {len(unseen)}개에 후보 {sum(map(len, unseen))}개가 "
                      "있습니다. 후보는 가리지 않고 저장합니다. 계속할까요?", parent=self):
            return
        self.finish_now(True)

    def cancel(self):
        if messagebox.askyesno("그만두기", "저장하지 않고 그만둘까요?", parent=self):
            self.finish_now(False)

    def finish_now(self, result):
        """묻지 않고 닫습니다."""
        if not self.winfo_exists():
            return
        self.grab_release()
        self.destroy()
        self.finish(result)

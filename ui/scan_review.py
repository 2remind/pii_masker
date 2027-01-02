"""스캔 쪽 확인 화면: 쪽 그림 위의 가림 상자를 빼고 더합니다.
화면에 켜진 상자가 곧 저장할 때 지워지는 곳입니다."""
import os
import tkinter as tk

import customtkinter as ctk
import pymupdf
from PIL import ImageTk

from core.model import MANUAL
from core.version import resource_path
from handlers.scan import ScanBox, view_matrix
from ui import theme

HINT = "상자 누르기: 빼기·다시 넣기 · 빈 곳 끌기: 새 상자 · Delete: 직접 그린 상자 지우기"
_DRAG = 4           # 이만큼(화면 점) 넘게 움직이면 누르기가 아니라 끌기입니다.
_CACHE = 6          # 기억해 두는 쪽 그림 수
_ZOOMS = (("page", "쪽 맞춤"), ("width", "폭 맞춤"), ("150", "150%"))


class ScanReviewWindow(ctk.CTkToplevel):
    """finish(상자 목록) 또는 finish(None: 이 파일 건너뛰기)."""

    def __init__(self, parent, path, views, finish):
        super().__init__(parent)
        self.title(f"스캔 쪽 확인 — {os.path.basename(path)}")
        self.iconbitmap(resource_path("moon_pseudonym.ico"))   # 안 정하면 CustomTkinter 기본 아이콘이 뜹니다.
        self.geometry("1000x820")
        self.minsize(720, 520)
        self.views = views
        self.finish = finish
        self.boxes = [box for view in views for box in view.boxes]
        self.index = 0
        self.visited = set()
        self.selected = None
        self.zoom_mode = "page"
        self.matrix = pymupdf.Matrix(1, 1)
        self.solid = tk.BooleanVar(self, False)
        self._images = {}
        self._photo = None
        self._press = None
        self._pending = None
        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self._build()
        self.bind("<Prior>", lambda e: self.go(self.index - 1))
        self.bind("<Next>", lambda e: self.go(self.index + 1))
        self.bind("<Delete>", lambda e: self.delete_selected())
        self.update_idletasks()
        self.go(0)
        self.after(200, self.focus_set)

    def _build(self):
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(10, 4))
        # 쪽 번호를 먼저 넣어 좁은 창에서도 잘리지 않게 합니다.
        self.page_label = ctk.CTkLabel(top, text="")
        self.page_label.pack(side="right")
        for text, step in (("이전", -1), ("다음", 1)):
            ctk.CTkButton(top, text=text, width=56,
                          command=lambda s=step: self.go(self.index + s)).pack(side="left", padx=(0, 6))
        ctk.CTkLabel(top, text="확대").pack(side="left", padx=(14, 6))
        for mode, text in _ZOOMS:
            ctk.CTkButton(top, text=text, width=64,
                          command=lambda m=mode: self.set_zoom(m)).pack(side="left", padx=(0, 4))
        ctk.CTkCheckBox(top, text="결과처럼 보기", variable=self.solid, command=self.draw,
                        **theme.CHECK).pack(side="left", padx=(10, 0))

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=14, pady=(4, 10))
        self.save_button = theme.PrimaryButton(bar, text="확인 완료 — 저장", width=160,
                                               command=self.accept)
        self.save_button.pack(side="right", padx=4)
        ctk.CTkButton(bar, text="이 파일 건너뛰기", width=140, height=theme.PRIMARY_H,
                      command=self.cancel).pack(side="right", padx=4)
        self.status = ctk.CTkLabel(bar, text="", anchor="w")
        self.status.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(self, text=HINT, anchor="w").pack(side="bottom", fill="x", padx=14)

        frame = ctk.CTkFrame(self)
        frame.pack(fill="both", expand=True, padx=14, pady=4)
        self.canvas = tk.Canvas(frame, highlightthickness=0, width=900, height=640, cursor="crosshair")
        theme.paint(self.canvas, background=("#98a2b3", "#3a3f45"))
        vertical = ctk.CTkScrollbar(frame, orientation="vertical", command=self.canvas.yview, height=100)
        horizontal = ctk.CTkScrollbar(frame, orientation="horizontal", command=self.canvas.xview, width=100)
        self.canvas.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        self.canvas.pack(side="left", fill="both", expand=True)
        at = lambda e: (self.canvas.canvasx(e.x), self.canvas.canvasy(e.y))
        self.canvas.bind("<ButtonPress-1>", lambda e: self.press(*at(e)))
        self.canvas.bind("<B1-Motion>", lambda e: self.move(*at(e)))
        self.canvas.bind("<ButtonRelease-1>", lambda e: self.release(*at(e)))
        self.canvas.bind("<MouseWheel>",
                         lambda e: self.canvas.yview_scroll(-e.delta // 120, "units"))
        self.canvas.bind("<Shift-MouseWheel>",
                         lambda e: self.canvas.xview_scroll(-e.delta // 120, "units"))
        self.canvas.bind("<Configure>", self._resized)

    # ───────────────────────── 쪽과 확대 ─────────────────────────
    def go(self, index):
        if not 0 <= index < len(self.views):
            return
        self.index = index
        self.selected = self._press = None
        self.draw()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def set_zoom(self, mode):
        self.zoom_mode = mode
        self.draw()

    def _zoom(self, view):
        if self.zoom_mode == "150":
            return 1.5 * self.winfo_fpixels("1i") / 72
        width, height = view.size if view.rotation % 180 == 0 else view.size[::-1]
        # 아직 화면에 놓이기 전에는 요청한 크기를 씁니다.
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        if canvas_width <= 1:
            canvas_width = self.canvas.winfo_reqwidth()
            canvas_height = self.canvas.winfo_reqheight()
        if self.zoom_mode == "width":
            return canvas_width / width
        return min(canvas_width / width, canvas_height / height)

    def _resized(self, event):
        if self._pending:
            self.after_cancel(self._pending)
        self._pending = self.after(150, self.draw)

    # ───────────────────────── 그리기 ─────────────────────────
    def draw(self):
        self._pending = None
        view = self.views[self.index]
        zoom = round(self._zoom(view), 3)
        key = self.index, zoom
        self.canvas.delete("all")
        try:
            if key not in self._images:
                while len(self._images) >= _CACHE:
                    del self._images[next(iter(self._images))]
                self._images[key] = view.image(zoom)
            self._photo = ImageTk.PhotoImage(self._images[key], master=self)
        except Exception:
            # 보지 못한 쪽은 확인한 것으로 치지 않습니다.
            self.canvas.create_text(20, 20, anchor="nw", text="쪽 그림을 만들지 못했습니다.",
                                    fill=theme.pick(theme.TEXT))
            self._update_state()
            return
        self.matrix = view_matrix(view.size, view.rotation, zoom)
        self.canvas.create_image(0, 0, anchor="nw", image=self._photo)
        self.canvas.configure(scrollregion=(0, 0, self._photo.width(), self._photo.height()))
        self.visited.add(self.index)
        self._draw_boxes()
        self._update_state()

    def _draw_boxes(self):
        self.canvas.delete("box")
        page = self.views[self.index].page
        for box in self.boxes:
            if box.page != page:
                continue
            rect = box.rect * self.matrix
            width = 3 if box is self.selected else 2
            if not box.on:
                style = dict(outline="#667085", dash=(4, 3), width=width, fill="")
            else:
                outline = "#175CD3" if box.source == MANUAL else "#D92D20"
                style = dict(outline=outline, width=width, fill="#F04438", stipple="gray50")
                if self.solid.get():
                    style.update(fill="black", stipple="")
            self.canvas.create_rectangle(*rect, tags="box", **style)

    def _update_state(self):
        view = self.views[self.index]
        self.page_label.configure(
            text=f"{self.index + 1} / {len(self.views)}쪽 (문서 {view.page + 1}쪽)")
        self.status.configure(text=f"확인한 쪽 {len(self.visited)}/{len(self.views)} "
                                   "(모든 쪽을 봐야 저장할 수 있습니다)")
        self.save_button.configure(state="normal" if self.can_save() else "disabled")

    # ───────────────────────── 상자 ─────────────────────────
    def toggle(self, box):
        box.on = not box.on
        self._draw_boxes()

    def add_box(self, page, rect):
        box = ScanBox(page, pymupdf.Rect(rect), source=MANUAL, type=MANUAL)
        self.boxes.append(box)
        self.selected = box
        self._draw_boxes()

    def delete_box(self, box):
        if box.source != MANUAL:
            return
        self.boxes = [b for b in self.boxes if b is not box]
        if self.selected is box:
            self.selected = None
        self._draw_boxes()

    def delete_selected(self):
        if self.selected is not None:
            self.delete_box(self.selected)

    def press(self, x, y):
        self._press = (x, y) if self.index in self.visited else None

    def move(self, x, y):
        if not self._press:
            return
        self.canvas.delete("rubber")
        self.canvas.create_rectangle(*self._press, x, y, outline="#175CD3", width=2, tags="rubber")

    def release(self, x, y):
        start, self._press = self._press, None
        self.canvas.delete("rubber")
        if not start:
            return
        view = self.views[self.index]
        if abs(x - start[0]) <= _DRAG and abs(y - start[1]) <= _DRAG:
            self._click(view.page, pymupdf.Point(x, y) * ~self.matrix)
            return
        rect = pymupdf.Rect(pymupdf.Point(start) * ~self.matrix,
                            pymupdf.Point(x, y) * ~self.matrix)
        rect.normalize()
        rect &= pymupdf.Rect(0, 0, *view.size)
        if rect.width >= 1 and rect.height >= 1:
            self.add_box(view.page, rect)

    def _click(self, page, point):
        here = sorted((b for b in self.boxes if b.page == page and point in b.rect),
                      key=lambda b: b.rect.get_area())
        if not here:
            self.selected = None
            self._draw_boxes()
            return
        # 겹쳐 있으면 켜진 것부터 차례로 끌 수 있게 합니다.
        self.selected = next((b for b in here if b.on), here[0])
        self.toggle(self.selected)

    # ───────────────────────── 마침 ─────────────────────────
    def can_save(self):
        return len(self.visited) == len(self.views)

    def accept(self):
        if self.can_save():
            self._close(self.boxes)

    def cancel(self):
        self._close(None)

    def _close(self, result):
        if self._pending:
            self.after_cancel(self._pending)
        self.grab_release()
        self.destroy()
        self.finish(result)

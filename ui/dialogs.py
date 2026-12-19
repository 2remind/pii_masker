"""작은 창들: 사용자 사전, 새 버전 안내."""
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

from core.settings import split_words
from core.version import VERSION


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


def show_update(parent, info):
    if messagebox.askyesno(
            "업데이트 안내",
            f"새 버전이 있습니다.\n\n현재 버전: {VERSION}\n최신 버전: {info['version']}\n\n"
            f"{str(info.get('notes', ''))}\n\n지금 다운로드 페이지를 여시겠습니까?", parent=parent):
        webbrowser.open(info["download_url"])

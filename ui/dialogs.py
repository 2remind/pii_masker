"""작은 창들: 사용자 사전, 프로그램 정보."""
import webbrowser
from tkinter import messagebox

import customtkinter as ctk

from core.model import Options
from core.normalize import compact
from core.replacer import Replacer, split_word
from core.settings import split_words
from core.version import APP_NAME, SOURCE_URL, VERSION, resource_path
from ui import theme


class WordsWindow(ctk.CTkToplevel):
    """사용자 사전 편집."""

    def __init__(self, parent, options, saved):
        super().__init__(parent)
        self.title("사용자 사전")
        self.iconbitmap(resource_path("moon_pseudonym.ico"))   # 안 정하면 CustomTkinter 기본 아이콘이 뜹니다.
        self.geometry("620x460")
        self.options, self.saved = options, saved
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(side="bottom", fill="x", padx=14, pady=10)
        ctk.CTkButton(bar, text="취소", width=100, command=self.destroy).pack(side="right", padx=4)
        theme.PrimaryButton(bar, text="저장", width=100, command=self.save).pack(side="right", padx=4)
        self.boxes = []
        for title, words in (("추가로 가릴 단어 (한 줄에 하나)\n원문=바꿀 말 로 적으면 그 말로 바꿉니다.", options.add_words),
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
        words = split_words(self.boxes[0].get("1.0", "end"))
        usable = Replacer(Options(add_words=words)).words
        wrong = [w for w in words if split_word(w)[1] and compact(split_word(w)[0]) not in usable]
        if wrong:
            messagebox.showwarning("사용자 사전", "바꿀 말에 바꿀 단어가 들어 있으면 쓸 수 없습니다.\n\n"
                                   + "\n".join(wrong[:5]), parent=self)
            return
        self.options.add_words = words
        self.options.exclude_words = split_words(self.boxes[1].get("1.0", "end"))
        self.saved()
        self.destroy()


class InfoWindow(ctk.CTkToplevel):
    """버전, 라이선스, 소스 주소, 오픈소스 고지."""

    ABOUT = (f"{APP_NAME} v{VERSION}\n"
             "Copyright (C) 2026 2remind\n"
             "GNU Affero General Public License v3.0 (AGPL-3.0) 으로 배포합니다. 보증은 없습니다.\n"
             f"소스 코드: {SOURCE_URL}\n\n"
             "가명으로 바꾼 문서도 개인정보일 수 있습니다. 밖으로 내보내기 전에 소속 기관의 기준을 확인하세요.")

    def __init__(self, parent):
        super().__init__(parent)
        self.title("프로그램 정보")
        self.iconbitmap(resource_path("moon_pseudonym.ico"))   # 안 정하면 CustomTkinter 기본 아이콘이 뜹니다.
        self.geometry("720x520")
        ctk.CTkLabel(self, text=self.ABOUT, justify="left", anchor="w").pack(
            fill="x", padx=14, pady=(12, 6))
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.pack(fill="x", padx=14)
        ctk.CTkButton(bar, text="라이선스 전문", width=130,
                      command=lambda: self.show("LICENSE")).pack(side="left", padx=(0, 8))
        ctk.CTkButton(bar, text="오픈소스 고지", width=130,
                      command=lambda: self.show("THIRD_PARTY_NOTICES.txt")).pack(side="left")
        ctk.CTkButton(bar, text="소스 코드 열기", width=130,
                      command=lambda: webbrowser.open(SOURCE_URL)).pack(side="right")
        self.text = ctk.CTkTextbox(self, border_width=1, wrap="word")
        self.text.pack(fill="both", expand=True, padx=14, pady=12)
        self.show("THIRD_PARTY_NOTICES.txt")
        self.after(100, self.grab_set)

    def show(self, name):
        try:
            with open(resource_path(name), encoding="utf-8") as stream:
                body = stream.read()
        except OSError:
            body = f"{name} 파일을 찾지 못했습니다. {SOURCE_URL} 에서 볼 수 있습니다."
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", body)
        self.text.configure(state="disabled")

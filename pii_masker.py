# -*- coding: utf-8 -*-
"""
개인정보 비식별화 도우미
 - 엑셀(.xlsx/.xlsm) · 한글(.hwpx) · PDF 파일을 끌어다 놓고 [비식별화 시작]을 누르면
   개인정보를 가리거나 가명으로 바꾼 새 파일을 저장합니다. 원본은 바꾸지 않습니다.
 - 모든 처리는 이 PC 안에서만 합니다. (인터넷은 새 버전 확인에만 사용)
"""
import customtkinter as ctk

from ui.app import FONT, App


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

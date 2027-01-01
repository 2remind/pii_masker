# -*- coding: utf-8 -*-
"""
Moon 가명화
 - 엑셀(.xlsx/.xlsm) · 한글(.hwpx) · PDF 파일을 끌어다 놓고 [시작]을 누르면
   개인정보를 가명으로 바꾸거나 가린 새 파일을 저장합니다. 원본은 바꾸지 않습니다.
 - 모든 처리는 이 PC 안에서만 합니다. (인터넷에 연결하지 않음)
"""
from ui.app import App


def main():
    App().mainloop()


if __name__ == "__main__":
    main()

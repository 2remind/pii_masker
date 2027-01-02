@echo off
rem Build a single exe: dist\moon_pseudonym.exe
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name moon_pseudonym --icon moon_pseudonym.ico ^
  --add-data "data;data" --add-data "moon_pseudonym.ico;." --add-data "LICENSE;." --add-data "THIRD_PARTY_NOTICES.txt;." ^
  --collect-data customtkinter --collect-all tkinterdnd2 ^
  --exclude-module pytest --exclude-module numpy --exclude-module pandas --exclude-module dateutil ^
  --exclude-module ssl --exclude-module _ssl --exclude-module yaml --exclude-module psutil --exclude-module sqlite3 --exclude-module pydoc_data ^
  --exclude-module win32ui --exclude-module pywin --exclude-module win32uiole --exclude-module dde --exclude-module olefile ^
  --exclude-module PIL._avif --exclude-module PIL.AvifImagePlugin ^
  --exclude-module PIL._webp --exclude-module PIL.WebPImagePlugin ^
  moon_pseudonym.py

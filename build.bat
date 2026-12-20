@echo off
rem Build a single exe: dist\pii_masker.exe
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name pii_masker --icon pii_masker.ico ^
  --add-data "data;data" --add-data "pii_masker.ico;." --add-data "LICENSE;." --add-data "THIRD_PARTY_NOTICES.txt;." ^
  --collect-data customtkinter --collect-all tkinterdnd2 ^
  --exclude-module pytest --exclude-module numpy --exclude-module pandas --exclude-module dateutil ^
  --exclude-module ssl --exclude-module _ssl --exclude-module yaml --exclude-module psutil --exclude-module sqlite3 --exclude-module pydoc_data ^
  --exclude-module win32ui --exclude-module pywin --exclude-module win32uiole --exclude-module dde --exclude-module olefile ^
  --exclude-module PIL._avif --exclude-module PIL.AvifImagePlugin ^
  --exclude-module PIL._webp --exclude-module PIL.WebPImagePlugin ^
  pii_masker.py

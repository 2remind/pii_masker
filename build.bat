@echo off
rem Build a single exe: dist\pii_masker.exe
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onefile --windowed --name pii_masker ^
  --add-data "data;data" --collect-all customtkinter --collect-all tkinterdnd2 ^
  --exclude-module pytest pii_masker.py

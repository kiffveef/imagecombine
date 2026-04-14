@echo off
echo === imagecombine ビルド ===

pip install pyinstaller customtkinter Pillow

pyinstaller imagecombine.spec --clean

echo.
echo ビルド完了: dist\imagecombine.exe
pause

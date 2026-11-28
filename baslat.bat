@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Sorbi Kampus
echo.
echo   Sorbi Kampus baslatiliyor...
echo   Birkac saniye sonra tarayici kendiliginden acilacak.
echo.
echo   BU PENCEREYI KAPATMA: kapatirsan uygulama da kapanir.
echo.
start "" cmd /c "timeout /t 5 >nul & start http://localhost:8000"
".venv\Scripts\python.exe" -m uvicorn app.main:app --port 8000
echo.
echo   Uygulama durdu. (Hata varsa yukarida yaziyor; "port" hatasi varsa uygulama zaten acik demektir.)
pause

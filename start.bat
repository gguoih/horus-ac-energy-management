@echo off
chcp 65001 >nul
title HORUS AC Energy Management — فاز ۱
echo ==========================================
echo HORUS AC Energy Management — فاز ۱
echo رابط کاربری اولیه (محلی، ویندوز)
echo ==========================================
echo.
echo فعال‌سازی محیط مجازی Python...
call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo خطا: نمی‌توان محیط مجازی را فعال کرد. اطمینان حاصل کنید که .venv وجود دارد.
    pause
    exit /b 1
)
echo.
echo راه‌اندازی Streamlit...
streamlit run app.py --server.port 8502

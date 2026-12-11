@echo off
echo ========================================================
echo   RETAIL BILLING SYSTEM - LOCAL MYSQL SERVER RUNNER
echo ========================================================
echo Database: MySQL (retail_billing_db on 127.0.0.1:3306)
echo SQLite: Completely Disabled
echo.
python manage.py runserver 127.0.0.1:8000
pause

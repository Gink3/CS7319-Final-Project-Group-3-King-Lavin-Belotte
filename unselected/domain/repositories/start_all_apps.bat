@echo off
REM Batch script to start all Flask database applications on Windows
REM This script opens each app in a separate command window

echo ============================================================
echo Starting all Flask database applications...
echo ============================================================

start "Inventory App" cmd /k "python inventory_app.py"
timeout /t 1 /nobreak >nul

start "Notifications App" cmd /k "python notifications_app.py"
timeout /t 1 /nobreak >nul

start "Reporting App" cmd /k "python reporting_app.py"
timeout /t 1 /nobreak >nul

start "Auth App" cmd /k "python auth_app.py"
timeout /t 1 /nobreak >nul

echo.
echo ============================================================
echo All apps started!
echo ============================================================
echo.
echo Running applications:
echo   - Inventory: http://localhost:5001
echo   - Notifications: http://localhost:5002
echo   - Reporting: http://localhost:5003
echo   - Auth: http://localhost:5004
echo.
echo Close the individual windows to stop each application.
echo.

@echo off
REM Setup script for Cohere API Key on Windows

echo.
echo ====================================
echo Hybrid RAG - Cohere Setup
echo ====================================
echo.

echo פה אתם יכולים להגדיר את ה-Cohere API Key
echo.
echo למידע נוסף, ראו: SETUP_COHERE.md
echo.

set /p COHERE_KEY="הכניסו את ה-Cohere API Key (או Ctrl+C להבטל): "

if "%COHERE_KEY%"=="" (
    echo.
    echo בוטל
    exit /b 1
)

REM Set the environment variable
setx COHERE_API_KEY "%COHERE_KEY%"

echo.
echo ====================================
echo [OK] Cohere API Key תוק הוגדר בהצלחה!
echo ====================================
echo.
echo כדי להשתמש בו:
echo 1. פתחו Terminal חדש (כדי שה-environment variable יתאפס)
echo 2. הרצו את ה-server: python src/app_flask_hybrid.py
echo.
echo לסוג אישור, כתבו:
echo   echo %%COHERE_API_KEY%%
echo.

pause

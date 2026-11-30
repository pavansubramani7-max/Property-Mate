@echo off
cd /d "C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate"

echo Stopping any existing process on port 8501...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501 " ^| findstr "LISTENING"') do (
    taskkill /PID %%a /F >nul 2>&1
)

echo Starting Property-Mate Streamlit on http://localhost:8501 ...
"C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe" -m streamlit run app.py --server.port 8501
pause

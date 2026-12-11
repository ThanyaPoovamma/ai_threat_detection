@echo off
setlocal

echo ============================================================
echo   AI-Powered Network Intrusion Detection System - Launcher
echo ============================================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at .venv\Scripts\python.exe
    echo Please create it first:
    echo     python -m venv .venv
    echo     .venv\Scripts\activate
    echo     pip install -r requirements.txt
    exit /b 1
)

if not exist "frontend\node_modules" (
    echo [ERROR] Frontend dependencies not found in frontend\node_modules
    echo Please install them first:
    echo     cd frontend ^&^& npm install
    exit /b 1
)

if not exist "models\artifacts\rf_pipeline.joblib" (
    echo [INFO] Trained model artifacts not found. Running training pipeline...
    ".venv\Scripts\python.exe" models\train.py
    if errorlevel 1 (
        echo [ERROR] Model training failed. Fix errors above and retry.
        exit /b 1
    )
)

echo [INFO] Starting FastAPI backend on http://127.0.0.1:8000 ...
start "NIDS Backend (FastAPI)" cmd /k "".venv\Scripts\python.exe" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"

echo [INFO] Starting React Vite frontend on http://localhost:5173 ...
start "NIDS Frontend (Vite)" cmd /k "cd frontend && npm run dev"

echo.
echo [READY] Open http://localhost:5173 in your browser.
echo Close the two opened terminal windows to stop the servers.
endlocal

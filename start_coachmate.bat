@echo off
setlocal enabledelayedexpansion
title CoachMate AI Launcher

echo ============================================================
echo   CoachMate AI - Cognitive Chess Tutor ^& Weakness Profiler
echo ============================================================
echo.

set "ROOT_DIR=%~dp0"
set "BACKEND_DIR=%ROOT_DIR%backend"
set "FRONTEND_DIR=%ROOT_DIR%frontend"

if not exist "%BACKEND_DIR%\venv\Scripts\python.exe" (
    echo [ERROR] Python virtualenv not found at "%BACKEND_DIR%\venv".
    echo Run: cd backend ^&^& python -m venv venv ^&^& venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

if not exist "%FRONTEND_DIR%\node_modules" (
    echo [INFO] Installing frontend Node dependencies...
    pushd "%FRONTEND_DIR%"
    call npm install
    popd
)

echo [1/4] Checking database connectivity...
pushd "%BACKEND_DIR%"
"%BACKEND_DIR%\venv\Scripts\python.exe" -c "import os; from dotenv import load_dotenv; load_dotenv('.env'); import psycopg2; conn = psycopg2.connect(os.environ['DATABASE_URL'], connect_timeout=3); conn.close()" >nul 2>&1
if errorlevel 1 (
    echo [WARN] Configured PostgreSQL/Supabase URL is unreachable.
    echo [INFO] Switching to local SQLite fallback: sqlite:///./sql_app.db
    set "DATABASE_URL=sqlite:///./sql_app.db"
    set "DIRECT_URL=sqlite:///./sql_app.db"
) else (
    echo [OK] PostgreSQL database connected.
)

echo [2/4] Initializing database tables and seeding sample puzzles...
"%BACKEND_DIR%\venv\Scripts\python.exe" -c "from app.core.database import Base, engine; import app.models; Base.metadata.create_all(bind=engine); print('Tables ready.')"
if exist "%BACKEND_DIR%\scripts\seed_puzzles.py" (
    "%BACKEND_DIR%\venv\Scripts\python.exe" "%BACKEND_DIR%\scripts\seed_puzzles.py" >nul 2>&1
)
popd

echo [3/4] Starting FastAPI Backend on http://localhost:8000 ...
start "CoachMate AI - Backend (FastAPI)" cmd /k "cd /d "%BACKEND_DIR%" && "%BACKEND_DIR%\venv\Scripts\uvicorn.exe" app.main:app --host 0.0.0.0 --port 8000 --reload"

echo [4/4] Starting Next.js Frontend on http://localhost:3000 ...
start "CoachMate AI - Frontend (Next.js)" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"

echo.
echo Waiting 5 seconds for servers to initialize...
timeout /t 5 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo CoachMate AI is running:
echo   Frontend: http://localhost:3000
echo   Backend:  http://localhost:8000/docs
echo.
pause

@echo off
setlocal enabledelayedexpansion
title CoachMate AI Launcher (Supabase)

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

echo [1/4] Verifying Supabase PostgreSQL connection...
pushd "%BACKEND_DIR%"
"%BACKEND_DIR%\venv\Scripts\python.exe" -c "from sqlalchemy import text; from app.core.database import engine; conn = engine.connect(); conn.execute(text('SELECT 1')); conn.close(); print('[OK] Connected to Supabase PostgreSQL.')"
if errorlevel 1 (
    echo [ERROR] Could not connect to Supabase PostgreSQL configured in backend\.env.
    echo Please verify DATABASE_URL / DIRECT_URL in backend\.env and your network connection.
    popd
    pause
    exit /b 1
)

echo [2/4] Applying Alembic migrations and verifying puzzles...
"%BACKEND_DIR%\venv\Scripts\python.exe" -m alembic upgrade head
if errorlevel 1 (
    echo [ERROR] Alembic migration failed against Supabase.
    popd
    pause
    exit /b 1
)
if exist "%BACKEND_DIR%\scripts\seed_puzzles.py" (
    "%BACKEND_DIR%\venv\Scripts\python.exe" "%BACKEND_DIR%\scripts\seed_puzzles.py"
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
echo CoachMate AI is running (Main DB: Supabase PostgreSQL):
echo   Frontend: http://localhost:3000
echo   Backend:  http://localhost:8000/docs
echo.
pause

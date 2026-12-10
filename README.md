# CoachMate AI (ChessNova)

> **Cognitive AI Chess Tutor, Behavioral Weakness Profiler & Over-the-Board (OTB) Board Digitizer**

CoachMate AI bridges the gap between raw chess engine evaluations and human mastery. Instead of dumping opaque centipawn numbers or spoiling tactics, it runs every game through a **4-stage cognitive pipeline**—combining **Stockfish MultiPV**, deterministic **bitboard motif detectors**, **Scikit-Learn behavioral clustering**, and a **board-in-loop Socratic AI tutor**.

---

## Core Capabilities

| Stage | Module | What It Does |
| --- | --- | --- |
| **1. Ingest & Digitize** | PGN, Lichess, Chess.com & OTB Vision | Parses PGNs with `[%clk]` clock tags, syncs public Lichess & Chess.com archives with deduplication, and perspective-warps physical board photos via OpenCV (`512x512`) into editable FENs. |
| **2. Evaluate & Ground** | Stockfish Pool + Bitboard Detectors | Single-pass `MultiPV=3` Stockfish analysis (`StockfishPool`), Lichess-style winning-chance curve (`cp_to_win_prob`), phase detection, and verifiable tactical/positional tagging (`fork`, `pin`, `skewer`, `back_rank_weakness`, `hanging_piece`, `missed_mate`, king shield). |
| **3. Profile Behavior** | 6-Axis Cognitive Chess DNA | Computes a 6-axis profile (`tactical_vision`, `opening_repertoire`, `middlegame_strategy`, `endgame_conversion`, `king_safety`, `time_management`), **Tilt Cascade Index**, **Clock-Pressure Blunder Ratio**, ECO opening collapse rates, and **K-Means** error clusters. |
| **4. Tutor & Drill** | Socratic AI + Shadow Replay + SM-2 | Interactive board-in-loop Socratic tutor (supports Gemini, OpenAI, Claude, Ollama, or zero-key deterministic coaching with anti-spoiler guardrails), **Shadow Replay** sparring from your own blunders, and **SM-2 spaced repetition** puzzles accepting all MultiPV-verified continuations. |

Additional platform features:
- **Play Arena (`/play`)**: Play solo against Stockfish at configurable depth/strength with 1-click import into full game analysis, or match live over WebSockets (`/ws/play/{user_id}`).
- **Coach Workspace (`/coach`)**: Supabase-backed student roster, private coach notes, homework assignments, and interactive classroom board controls.
- **Learning Center (`/learning`)**: Structured courses and interactive board lessons with progress tracking.

---

## Architecture

```mermaid
flowchart LR
    U["Browser (Next.js 16 + React 19)"] -->|NextAuth Session + BFF Proxy /api/backend/*| FE["Next.js App Router + Prisma"]
    U -->|WebSocket /ws/play| BE["FastAPI Backend (:8000)"]
    FE -->|HS256 Signed JWT| BE
    FE <-->|Prisma Client| DB[("Supabase PostgreSQL")]
    BE <-->|SQLAlchemy + Alembic| DB
    BE <-->|UCI Pool| SF["Stockfish Engine"]
    BE <-->|Async HTTP| EXT["Lichess / Chess.com / LLM APIs"]
```

### Key Architectural Decisions
- **BFF JWT Proxy (`frontend/app/api/backend/[...path]/route.ts`)**: NextAuth manages user sessions in the browser, while the Next.js server signs short-lived `HS256` JWTs (`AUTH_SECRET`) for every upstream FastAPI call—including multipart OTB image uploads and `text/event-stream` (SSE) analysis streams.
- **Unified Supabase PostgreSQL Schema**: Next.js (Prisma) and FastAPI (SQLAlchemy + Alembic) share the same Supabase PostgreSQL database (`DATABASE_URL` via Supavisor pooler + `DIRECT_URL` for DDL/migrations).
- **Thread-Safe Stockfish & SSE Streaming**: Persistent `StockfishPool` workers avoid process-spawn overhead during MultiPV analysis, while `AnalysisProgressBus` uses `loop.call_soon_threadsafe` to stream real-time move-by-move progress over SSE.

---

## Tech Stack

- **Frontend**: Next.js 16 (App Router, Turbopack), React 19, TypeScript, Tailwind CSS v4, NextAuth v5, Prisma, `react-chessboard`, `chess.js`, Chart.js (`react-chartjs-2`), Framer Motion, Lucide Icons
- **Backend**: FastAPI, Python 3.10+, SQLAlchemy 2, Alembic, `python-chess`, Stockfish UCI, Scikit-Learn, OpenCV (`opencv-python-headless`), NumPy, HTTPX
- **Database & Infra**: Supabase (PostgreSQL), SQLite local fallback (`start_coachmate.bat`), Redis, Docker Compose

---

## Getting Started

### Prerequisites
- **Node.js** 18+ and `npm`
- **Python** 3.10+
- **Stockfish binary** (e.g., placed at `backend/stockfish_dir/stockfish/stockfish-windows-x86-64-avx2.exe` on Windows, or `/usr/games/stockfish` in Linux/Docker)
- **PostgreSQL / Supabase** database (or local PostgreSQL / Docker Compose)

### 1. Configure Environment Variables

Create **`backend/.env`**:
```env
DATABASE_URL=postgresql://USER:PASSWORD@HOST:6543/postgres?pgbouncer=true
DIRECT_URL=postgresql://USER:PASSWORD@HOST:5432/postgres
REDIS_URL=redis://localhost:6379/0
STOCKFISH_PATH=stockfish_dir/stockfish/stockfish-windows-x86-64-avx2.exe
AUTH_SECRET=replace-with-shared-random-secret

# Optional: Enable LLM-powered Socratic explanations (falls back to deterministic engine if omitted)
# AI_PROVIDER=gemini
# GEMINI_API_KEY=
# OPENAI_API_KEY=
# ANTHROPIC_API_KEY=
```

Create **`frontend/.env`**:
```env
AUTH_SECRET=replace-with-shared-random-secret
DATABASE_URL="postgresql://USER:PASSWORD@HOST:6543/postgres?pgbouncer=true"
DIRECT_URL="postgresql://USER:PASSWORD@HOST:5432/postgres"
NEXT_PUBLIC_API_URL="http://localhost:8000"
```

> **Note:** `AUTH_SECRET` must match across `backend/.env` and `frontend/.env` so the Next.js BFF proxy and FastAPI share JWT trust.

### 2. Backend Setup & Database Migration

```powershell
cd backend
python -m venv venv
.\venv\Scripts\pip install -r requirements.txt

# Apply Alembic migrations (uses DIRECT_URL if set, otherwise DATABASE_URL)
.\venv\Scripts\alembic.exe upgrade head

# Seed starter puzzles & sample course
.\venv\Scripts\python.exe scripts\seed_puzzles.py

# Start FastAPI server
.\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 3. Frontend Setup

```powershell
cd frontend
npm install
npx prisma generate
npm run dev
```

Or on Windows, use the one-click launcher from the repository root:
```powershell
.\start_coachmate.bat
```

### 4. Optional: Local Infrastructure with Docker Compose

```bash
docker compose up -d
```

Open **`http://localhost:3000`** in your browser and **`http://localhost:8000/docs`** for interactive OpenAPI documentation.

---

## Verification & Testing

### Backend Test Suite (`pytest`)
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest tests -q
```
Covers authentication, PGN parsing & analysis, deterministic bitboard motif detection, Cognitive Chess DNA profiling, Socratic AI anti-spoiler guardrails & session API, MultiPV puzzle validation & Shadow Replay, and OpenCV board scanning.

### Frontend Typecheck & Lint
```powershell
cd frontend
npx tsc --noEmit
npm run lint
```

---

## Repository Structure

```text
.
├── backend/
│   ├── app/
│   │   ├── ai/              # Multi-provider & deterministic Socratic coaching engine
│   │   ├── analytics/       # 6-axis Chess DNA, Tilt Index, K-Means clustering
│   │   ├── api/             # FastAPI routers (auth, chess, profile, puzzles, socratic, vision, ws, learning, coach, payments)
│   │   ├── chess/           # StockfishPool, MultiPV analyzer, SSE progress bus, bitboard detectors
│   │   ├── core/            # Pydantic settings, SQLAlchemy engine, JWT & bcrypt security
│   │   ├── integrations/    # Lichess & Chess.com async clients
│   │   ├── models/          # SQLAlchemy ORM models
│   │   └── vision/          # OpenCV perspective warp & board digitizer
│   ├── migrations/          # Alembic schema migrations
│   ├── scripts/             # Idempotent puzzle & course seeding
│   └── tests/               # Pytest unit & integration tests
├── frontend/
│   ├── app/                 # Next.js App Router pages & BFF/auth/coach/stripe API routes
│   ├── components/          # Interactive chessboard, Socratic tutor, CoachWorkspace, OTB scanner, charts
│   ├── lib/                 # Prisma client & utilities
│   ├── prisma/              # Prisma PostgreSQL schema
│   ├── auth.ts              # NextAuth v5 credentials configuration
│   └── middleware.ts        # Route protection
├── docs/                    # Detailed engineering documentation
├── docker-compose.yml       # Local Postgres + Redis stack
└── start_coachmate.bat      # Windows launcher
```

---

## Documentation
See [docs/PRODUCT_DOCUMENTATION.md](docs/PRODUCT_DOCUMENTATION.md) for the complete module inventory, API reference, and engineering specifications.

# CoachMate AI — Comprehensive Product & Engineering Documentation

**Product:** CoachMate AI (Cognitive Chess Tutor, Behavioral Weakness Profiler & OTB Board Digitizer)  
**Version:** 2.0.0 (B.E. Stage-I Release)  
**Organization:** Department of Computer Engineering, PVPIT, Bavdhan, Pune (SPPU)  
**Team:** Shreya Joshi (Leader), Himesh Kolcharlwar, Pradnya Dokh, Pranita Chavan  
**Project Guide:** Prof. Krupa P  

---

## 1. Executive Product Summary

**CoachMate AI** solves *The Evaluation Paradox* in chess training: engines like Stockfish output superhuman numeric evaluations (`+2.45`, `-1.80`) without explaining the tactical or positional ideas behind mistakes, while commercial apps show canned one-line blurbs that spoil the answer and ignore cross-game behavioral triggers.

CoachMate AI turns every played game (manual PGN, Lichess, Chess.com, or physical over-the-board photo) into a four-stage learning loop:
1. **Ingest & Digitize** (`PGN / Lichess / Chess.com / OTB Camera Scanner`)
2. **Evaluate & Ground** (`StockfishPool MultiPV=3` + `python-chess` Bitboard Motif Detectors)
3. **Profile Behavior** (`6-Axis Cognitive Chess DNA` + `Tilt Cascade` + `Scikit-Learn K-Means`)
4. **Tutor & Drill** (`Board-in-Loop Socratic AI` -> `Shadow Replay` -> `MultiPV SM-2 Curriculum`)

---

## 2. Quickstart & Run Commands

### Option A: One-Click Windows Launcher
Double-click or run from PowerShell/CMD:
```powershell
.\start_coachmate.bat
```
What `start_coachmate.bat` automates:
1. Checks `backend\venv` and `frontend\node_modules`.
2. Tests connectivity to `DATABASE_URL` in `backend\.env`; if the remote PostgreSQL/Supabase instance is unreachable, automatically switches to local SQLite (`sqlite:///./sql_app.db`).
3. Initializes database tables via SQLAlchemy and seeds starter puzzles (`backend\scripts\seed_puzzles.py`).
4. Launches FastAPI (`http://localhost:8000`) and Next.js (`http://localhost:3000`) in separate titled windows and opens `http://localhost:3000`.

### Option B: Manual Terminal Commands (Two Terminals)

**Terminal 1 — FastAPI Backend:**
```powershell
cd c:\Users\himes\Desktop\chess\backend
# Optional if remote Postgres is unreachable:
$env:DATABASE_URL="sqlite:///./sql_app.db"
.\venv\Scripts\python.exe -c "from app.core.database import Base, engine; import app.models; Base.metadata.create_all(bind=engine)"
.\venv\Scripts\python.exe scripts\seed_puzzles.py
.\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 — Next.js 16 Frontend:**
```powershell
cd c:\Users\himes\Desktop\chess\frontend
npm run dev
```

**Access URLs:**
- Web App: `http://localhost:3000`
- FastAPI Interactive Swagger Docs: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

---

## 3. Environment Variables Reference

### `backend/.env`
| Variable | Required | Default / Example | Purpose |
| --- | --- | --- | --- |
| `DATABASE_URL` | Yes | `sqlite:///./sql_app.db` or Postgres URI | Primary SQLAlchemy database |
| `STOCKFISH_PATH` | Yes | `stockfish_dir/stockfish/stockfish-windows-x86-64-avx2.exe` | Native Stockfish UCI binary |
| `STOCKFISH_POOL_SIZE` | No | `2` | Persistent engine pool worker count |
| `AUTH_SECRET` | Yes | Must match `frontend/.env` | Shared HS256 JWT signing secret |
| `AI_PROVIDER` | No | Auto-detect or `deterministic` | `gemini`, `openai`, `claude`, `ollama`, `deterministic` |
| `GEMINI_API_KEY` / `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` | No | `""` | Optional LLM provider keys (works zero-key via deterministic fallback) |
| `OLLAMA_BASE_URL` | No | `http://localhost:11434` | Local LLaMA-3 / Qwen endpoint |
| `CHESS_VISION_MODEL_PATH` | No | `""` | Optional local `.onnx` piece classifier weights |

### `frontend/.env`
| Variable | Required | Default / Example | Purpose |
| --- | --- | --- | --- |
| `AUTH_SECRET` | Yes | Must match `backend/.env` | NextAuth + BFF JWT signing key |
| `NEXT_PUBLIC_API_URL` | Yes | `http://localhost:8000` | FastAPI base URL for WebSocket & BFF proxy |
| `BACKEND_URL` | No | `http://localhost:8000` | Server-side SSR/proxy FastAPI target |

---

## 4. System Architecture & Module Inventory

### Backend (`backend/app/`)
| Module | Responsibility |
| --- | --- |
| [main.py](file:///c:/Users/himes/Desktop/chess/backend/app/main.py) | FastAPI app lifespan, CORS, router mounting (`/api/auth`, `/api/chess`, `/api/profile`, `/api/puzzles`, `/api/coach-ai`, `/api/vision`, `/ws`) |
| [chess/engine.py](file:///c:/Users/himes/Desktop/chess/backend/app/chess/engine.py) | Thread-safe `StockfishPool`, `analyze_multipv`, `evaluate_candidate_move`, `cp_to_win_prob`, `[%clk]` PGN parser |
| [chess/detectors.py](file:///c:/Users/himes/Desktop/chess/backend/app/chess/detectors.py) | Deterministic bitboard detectors (`fork`, `pin`, `skewer`, `back_rank_weakness`, `hanging_piece`, `missed_mate`, king shield, phase classifier, board arrows) |
| [chess/analyzer.py](file:///c:/Users/himes/Desktop/chess/backend/app/chess/analyzer.py) | Background single-pass MultiPV analyzer, SSE `progress_bus`, automatic MultiPV puzzle extractor, ECO repertoire updater |
| [analytics/profiler.py](file:///c:/Users/himes/Desktop/chess/backend/app/analytics/profiler.py) | 6-axis Cognitive Chess DNA calculator, Tilt Cascade Index, Clock-Pressure Blunder Ratio, Scikit-Learn K-Means anomaly clustering |
| [ai/coach.py](file:///c:/Users/himes/Desktop/chess/backend/app/ai/coach.py) | Multi-provider LLM adapter (`Gemini`, `OpenAI`, `Claude`, `Ollama`, `DeterministicSocraticCoach`) + anti-spoiler guardrail |
| [api/socratic.py](file:///c:/Users/himes/Desktop/chess/backend/app/api/socratic.py) | Stateful Board-in-Loop Socratic session endpoints (`/sessions`, `/move`, `/chat`) |
| [vision/board_scanner.py](file:///c:/Users/himes/Desktop/chess/backend/app/vision/board_scanner.py) | OpenCV Canny + 4-point perspective warp (`512x512`) + 64-square slicer + pluggable ONNX/Vision-LLM/heuristic classifier |
| [integrations/lichess.py](file:///c:/Users/himes/Desktop/chess/backend/app/integrations/lichess.py) & [chesscom.py](file:///c:/Users/himes/Desktop/chess/backend/app/integrations/chesscom.py) | Async public game archive sync with `external_game_id` deduplication |

### Frontend (`frontend/`)
| Route / Component | Responsibility |
| --- | --- |
| [api/backend/[...path]/route.ts](file:///c:/Users/himes/Desktop/chess/frontend/app/api/backend/%5B...path%5D/route.ts) | Authenticated NextAuth -> HS256 JWT BFF proxy supporting JSON, multipart uploads, and SSE streaming |
| [dashboard/page.tsx](file:///c:/Users/himes/Desktop/chess/frontend/app/dashboard/page.tsx) | 6-Axis Cognitive Chess DNA Radar, Rating/Accuracy trends, Tilt Triggers, and Adaptive Training CTAs |
| [analyze/page.tsx](file:///c:/Users/himes/Desktop/chess/frontend/app/analyze/page.tsx) & [OtbScannerModal.tsx](file:///c:/Users/himes/Desktop/chess/frontend/components/OtbScannerModal.tsx) | PGN paste, Lichess sync, Chess.com sync, and Physical OTB Camera/Photo Scanner with 1-click FEN editor |
| [analyze/[id]/AnalysisWorkspace.tsx](file:///c:/Users/himes/Desktop/chess/frontend/app/analyze/%5Bid%5D/AnalysisWorkspace.tsx) | Live SSE progress, clickable SVG evaluation timeline, motif chips, clock flags, and direct Socratic/Shadow Replay launch |
| [components/SocraticBoardCoach.tsx](file:///c:/Users/himes/Desktop/chess/frontend/components/SocraticBoardCoach.tsx) | Interactive Board-in-Loop Socratic Tutor with live arrows, candidate-move refutation, hints, and Shadow Replay unlock |
| [puzzles/page.tsx](file:///c:/Users/himes/Desktop/chess/frontend/app/puzzles/page.tsx) | SM-2 Adaptive Curriculum (MultiPV `accepted_moves`) + Shadow Replay sparring mode against Stockfish |

---

## 5. REST & Streaming API Reference

| Method & Endpoint | Auth | Description |
| --- | --- | --- |
| `POST /api/auth/register` | Public | Register a new player account |
| `POST /api/auth/login-json` | Public | Verify credentials and issue HS256 JWT (used by NextAuth) |
| `GET /api/auth/ws-token` | Bearer | Issue short-lived WebSocket token for live play |
| `POST /api/chess/import_game` | Bearer | Import PGN and queue single-pass Stockfish MultiPV analysis |
| `POST /api/chess/import_lichess` | Bearer | Sync recent Lichess games (`username`, `max_games`) |
| `POST /api/chess/import_chesscom` | Bearer | Sync recent Chess.com monthly archive games |
| `GET /api/chess/{game_id}` | Bearer | Full game moves, MultiPV lines, motifs, clock flags, and summary |
| `GET /api/chess/{game_id}/stream` | Bearer | Server-Sent Events (SSE) live analysis progress stream |
| `GET /api/profile` | Bearer | 6-Axis Chess DNA, Tilt Index, Clock Ratio, K-Means triggers, Repertoire |
| `POST /api/coach-ai/sessions` | Bearer | Start Socratic coaching session from blunder, FEN, or weakest DNA axis |
| `POST /api/coach-ai/sessions/{id}/move` | Bearer | Test candidate move live against Stockfish refutation PV |
| `POST /api/coach-ai/sessions/{id}/chat` | Bearer | Free-form coaching question or progressive hint (`hint_level`) |
| `POST /api/vision/scan-board` | Bearer | Upload board photo (`multipart/form-data`) -> warped preview + FEN |
| `GET /api/puzzles/curriculum` | Bearer | Personalized SM-2 daily queue + weakest axis stats |
| `POST /api/puzzles/{id}/validate-move` | Bearer | Validate puzzle move against MultiPV `accepted_moves` |
| `POST /api/puzzles/{id}/attempt` | Bearer | Record SM-2 spaced repetition outcome |
| `POST /api/puzzles/shadow-replay/start` | Bearer | Load user blunder FEN for Stockfish sparring |
| `POST /api/puzzles/shadow-replay/step` | Bearer | Evaluate user move & play Stockfish reply |

---

## 6. Verification, Testing & Benchmarks

Run backend automated tests and live benchmarks:
```powershell
cd c:\Users\himes\Desktop\chess\backend
.\venv\Scripts\python.exe -m pytest tests/ -v
.\venv\Scripts\python.exe scripts\run_benchmarks.py
```

Run frontend validation & production build:
```powershell
cd c:\Users\himes\Desktop\chess\frontend
npx prisma validate
npm run build
```

**Verified Stage-I Benchmarks (`backend/scripts/run_benchmarks.py`):**
- **16-Ply MultiPV=3 Analysis (Depth 10):** `1.641 s` vs. `14.531 s` legacy spawn-per-move (**8.85× speedup**).
- **Live Socratic Candidate Refutation (Depth 12):** `389.1 ms`.
- **Deterministic Bitboard Motif Detectors:** `6/6` (`100.0%`), `1.816 ms` avg latency.
- **OpenCV Perspective Warp + 64-Square Slicer (10 images):** `100.0%` contour detection, `37.67 ms` avg (`51.55 ms` P95).
- **Automated Test Suite:** `15/15` tests passing in `10.27 s`.

---

## 7. Fair-Play Policy & Licensing
- **Fair Play:** All Stockfish analysis and Socratic tutoring operate strictly **post-game** or on static training positions; live in-game assistance is never exposed during WebSocket matches (`/ws/play`).
- **Licensing:** Stockfish binaries included under `backend/stockfish_dir/` and `stockfish/` are licensed under **GPL-3.0**. Ensure source availability notices are preserved when distributing binaries.

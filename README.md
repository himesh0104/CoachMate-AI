# CoachMate-AI

**CoachMate AI** — Cognitive Chess Tutor, Behavioral Weakness Profiler & Over-the-Board (OTB) Digitizer.

## Overview

CoachMate AI turns played games (manual PGN, Lichess, Chess.com, or physical OTB board photos) into an interactive four-stage training workflow:

1. **Ingest & Digitize** — PGN import, Lichess / Chess.com sync, and OTB camera board scanner.
2. **Evaluate & Ground** — MultiPV Stockfish analysis paired with `python-chess` tactical/positional motif detectors.
3. **Profile Behavior** — 6-axis Cognitive Chess DNA, tilt cascade analysis, and K-Means player clustering.
4. **Tutor & Drill** — Board-in-loop Socratic AI coaching, shadow replay, and SM-2 spaced-repetition puzzle curriculum.

## Tech Stack

- **Frontend:** Next.js (App Router), React, TypeScript, Tailwind CSS, Prisma, NextAuth, `react-chessboard`, `chess.js`
- **Backend:** FastAPI, Python, SQLAlchemy, Alembic, `python-chess`, Stockfish, Scikit-Learn
- **Infrastructure:** PostgreSQL / SQLite fallback, Redis, Docker Compose

## Quickstart

1. Copy `.env.example` and configure environment variables in `backend/.env` and `frontend/.env`.
2. Download the Stockfish binary for your OS and set `STOCKFISH_PATH` in `backend/.env`.
3. Run the Windows one-click launcher:
   ```powershell
   .\start_coachmate.bat
   ```
   Or follow the manual setup instructions in [docs/PRODUCT_DOCUMENTATION.md](docs/PRODUCT_DOCUMENTATION.md).

import asyncio
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import chess
import chess.engine
import cv2
import numpy as np

from app.chess.detectors import analyze_position_signals
from app.chess.engine import ChessEngine
from app.core.config import settings
from app.vision.board_scanner import scan_board_image

SAMPLE_PGN = """[Event "Benchmark"]
[White "PlayerA"]
[Black "PlayerB"]
[Result "1-0"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. c3 Nf6 5. d4 exd4 6. cxd4 Bb4+ 7. Bd2 Bxd2+ 8. Nbxd2 d5 1-0
"""


def benchmark_engine_pool():
    eng = ChessEngine()
    parsed = eng.parse_pgn(SAMPLE_PGN)[0]["moves"]
    depth = 10

    # 1. Legacy naive approach: spawn & quit Stockfish twice per move
    t0 = time.perf_counter()
    for m in parsed:
        for fen in (m["fen_before"], m["fen_after"]):
            proc = chess.engine.SimpleEngine.popen_uci(settings.STOCKFISH_PATH)
            proc.analyse(chess.Board(fen), chess.engine.Limit(depth=depth))
            proc.quit()
    legacy_sec = time.perf_counter() - t0

    # 2. CoachMate persistent StockfishPool single-pass MultiPV=3
    t1 = time.perf_counter()
    eng.analyze_multipv(parsed[0]["fen_before"], depth=depth, multipv=3)
    for m in parsed:
        eng.analyze_multipv(m["fen_after"], depth=depth, multipv=3)
    pool_sec = time.perf_counter() - t1

    # Candidate evaluation latency
    t2 = time.perf_counter()
    eng.evaluate_candidate_move(parsed[2]["fen_before"], "c2c3", depth=12)
    cand_ms = (time.perf_counter() - t2) * 1000.0

    if eng._pool is not None:
        eng._pool.close_all()

    return {
        "plies": len(parsed),
        "depth": depth,
        "legacy_spawn_per_move_sec": round(legacy_sec, 3),
        "coachmate_pool_multipv_sec": round(pool_sec, 3),
        "speedup_factor": round(legacy_sec / max(0.001, pool_sec), 2),
        "candidate_eval_ms": round(cand_ms, 1),
    }


def benchmark_detectors():
    cases = [
        ("fork", "3r3k/8/8/4N3/8/8/8/4K3 w - - 0 1", "e1e2", "e5f7", None),
        ("back_rank_weakness", "6k1/5ppp/8/8/8/8/5PPP/6K1 w - - 0 30", "g1h1", "h2h3", None),
        ("pin", "4k3/8/2n5/1B6/8/8/8/4K3 w - - 0 1", "e1d1", "b5c6", None),
        ("pin", "4k3/8/2n5/8/8/3B4/8/4K3 w - - 0 1", "e1d1", "d3b5", None),
        ("missed_mate", "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4", "a2a3", "h5f7", 1),
        ("hanging_piece", "4k3/8/8/3n4/8/8/3Q4/4K3 w - - 0 1", "e1f1", "d2d5", None),
    ]
    hits = 0
    t0 = time.perf_counter()
    for expected, fen, played, best, mate in cases:
        sig = analyze_position_signals(fen, played, best, [best], ply=25, mate_score_before=mate)
        if expected in sig["tactical_motifs"] or expected == sig["sub_classification"]:
            hits += 1
    elapsed_ms = ((time.perf_counter() - t0) / len(cases)) * 1000.0
    return {
        "cases": len(cases),
        "hits": hits,
        "accuracy_pct": round((hits / len(cases)) * 100.0, 1),
        "avg_latency_ms": round(elapsed_ms, 3),
    }


def benchmark_vision():
    img = np.full((720, 720, 3), 35, dtype=np.uint8)
    board = np.zeros((480, 480, 3), dtype=np.uint8)
    step = 60
    for r in range(8):
        for c in range(8):
            color = (232, 228, 215) if (r + c) % 2 == 0 else (112, 142, 92)
            board[r * step : (r + 1) * step, c * step : (c + 1) * step] = color
    img[120:600, 120:600] = board
    ok, buf = cv2.imencode(".png", img)
    assert ok
    raw = buf.tobytes()

    latencies = []
    contour_hits = 0
    for _ in range(10):
        t0 = time.perf_counter()
        res = asyncio.run(scan_board_image(raw, turn="w", orientation="white"))
        latencies.append((time.perf_counter() - t0) * 1000.0)
        if res["contour_detected"]:
            contour_hits += 1

    return {
        "runs": 10,
        "contour_detection_rate_pct": round((contour_hits / 10) * 100.0, 1),
        "avg_pipeline_ms": round(sum(latencies) / len(latencies), 2),
        "p95_pipeline_ms": round(sorted(latencies)[8], 2),
    }


if __name__ == "__main__":
    results = {
        "engine": benchmark_engine_pool(),
        "detectors": benchmark_detectors(),
        "vision": benchmark_vision(),
    }
    print(json.dumps(results, indent=2))

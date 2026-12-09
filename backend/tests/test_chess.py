import pytest
from app.chess.engine import ChessEngine
from app.core.config import settings

engine = ChessEngine()

def test_legal_moves():
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    moves = engine.get_legal_moves(fen)
    assert "e2e4" in moves
    assert "e7e5" not in moves # Black's move, not legal for White

def test_validate_move():
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    assert engine.validate_move(fen, "e2e4") == True
    assert engine.validate_move(fen, "e2e5") == False # Illegal move length for pawn

def test_parse_pgn():
    pgn = """[Event "FIDE World Cup 2017"]
[Site "Tbilisi GEO"]
[Date "2017.09.09"]
[Round "4.1"]
[White "Carlsen, M."]
[Black "Bu Xiangzhi"]
[Result "0-1"]
[WhiteElo "2827"]
[BlackElo "2710"]
[EventDate "2017.09.03"]
[ECO "C55"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 0-1
"""
    games = engine.parse_pgn(pgn)
    assert len(games) == 1
    game = games[0]
    assert game["headers"]["White"] == "Carlsen, M."
    assert len(game["moves"]) == 6
    assert game["moves"][0]["san"] == "e4"
    assert game["moves"][0]["uci"] == "e2e4"

@pytest.mark.skipif(not settings.STOCKFISH_PATH or settings.STOCKFISH_PATH == "stockfish", reason="Stockfish might not be installed in CI")
def test_stockfish_analysis():
    # Only run this locally if stockfish is accessible
    fen = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
    try:
        analysis = engine.analyze_position(fen, depth=1)
        assert analysis["best_move"] is not None
        assert "evaluation_cp" in analysis
    except FileNotFoundError:
        pass

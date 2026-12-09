import chess
from app.chess.detectors import analyze_position_signals, classify_phase
from app.chess.engine import ChessEngine, cp_to_win_prob, parse_clock_seconds


def test_cp_to_win_prob_and_clock_parser():
    assert cp_to_win_prob(0, None, "w") == 50.0
    assert cp_to_win_prob(300, None, "w") > 70.0
    assert cp_to_win_prob(None, 3, "w") == 100.0
    assert cp_to_win_prob(None, 3, "b") == 0.0
    assert parse_clock_seconds("{[%clk 0:04:32]}") == 272
    assert parse_clock_seconds("") is None


def test_phase_classifier():
    opening_board = chess.Board()
    assert classify_phase(opening_board, 6) == "opening"

    endgame_board = chess.Board("8/8/4k3/8/8/4K3/4R3/8 w - - 0 40")
    assert classify_phase(endgame_board, 80) == "endgame"


def test_detect_fork_and_back_rank():
    # White knight on d5 forks black king e7 & rook c7 after Nxc7+ -> wait let's test direct Nd5->c7 fork
    fen = "4k3/8/8/3N4/8/8/4r3/4K3 w - - 0 1"
    # Move d5->c7 or f6? Wait: c7 attacks e8? No, d5->f6 checks e8? Let's use real fork: Nf6+ forks King on e8? No, Nf6+ attacks e8? Wait: from f6, knight attacks e8(±1,±2? f6 is file 5, rank 5; e8 is file 4, rank 7 -> diff (1,2) YES!) and g8/h7/d7/d5/e4/g4/h5! Put rook on d7!
    fork_fen = "4k3/3r4/8/4N3/8/8/8/4K3 w - - 0 1"
    # Played passive Ke2 instead of Nf6+ (Wait: e5->f7 forks e8? No e5(4,4) -> d7 is capture, e5->c6 forks d8? Let's put Black King g8, Black Rook c8 -> Ne7+? e5->c6 is (2,1), c6->e7? Let's use e5->f7? Wait: f7(5,6) attacks g5/h6/h8/d8/d6/e5. Put King g8(6,7)? No, f7->g8 is (1,1). Put King h8(7,7) and Rook d8(3,7) -> Nf7+! Wait: f7(5,6) to h8(7,7) is (2,1), f7(5,6) to d8(3,7) is (-2,1) -> ROYAL FORK!)
    royal_fork_fen = "3r3k/8/8/4N3/8/8/8/4K3 w - - 0 1"
    sig = analyze_position_signals(
        fen_before=royal_fork_fen,
        played_uci="e1e2",
        best_uci="e5f7",
        pv_uci=["e5f7", "h8g8", "f7d8"],
        ply=30,
    )
    assert "fork" in sig["tactical_motifs"]
    assert len(sig["board_annotations"]["arrows"]) >= 1

    # Back-rank weakness check: White king trapped in corner behind g2,h2 pawns
    back_rank_fen = "6k1/5ppp/8/8/8/8/5PPP/6K1 w - - 0 30"
    br_sig = analyze_position_signals(
        fen_before=back_rank_fen,
        played_uci="g1h1",
        best_uci="h2h3",
        ply=60,
    )
    assert "back_rank_weakness" in br_sig["tactical_motifs"]
    assert br_sig["classification"] == "king_safety"


def test_parse_pgn_with_clocks():
    pgn = """[Event "Blitz"]
[White "A"]
[Black "B"]
[Result "1-0"]

1. e4 {[%clk 0:03:00]} e5 {[%clk 0:03:00]} 2. Nf3 {[%clk 0:02:55]} 1-0
"""
    eng = ChessEngine()
    parsed = eng.parse_pgn(pgn)
    assert len(parsed) == 1
    assert parsed[0]["moves"][0]["clock_time"] == 180
    assert parsed[0]["moves"][2]["clock_time"] == 175
    assert parsed[0]["moves"][2]["time_spent_sec"] == 5

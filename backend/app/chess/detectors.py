from typing import Any, Dict, List, Optional, Tuple
import chess

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 300,
    chess.BISHOP: 320,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

PIECE_NAMES = {
    chess.PAWN: "pawn",
    chess.KNIGHT: "knight",
    chess.BISHOP: "bishop",
    chess.ROOK: "rook",
    chess.QUEEN: "queen",
    chess.KING: "king",
}


def classify_phase(board: chess.Board, ply: int) -> str:
    """Determine game phase deterministically from material count and ply."""
    non_pawn_material = 0
    queens = 0
    minors_majors = 0
    for piece_type in (chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN):
        count = len(board.pieces(piece_type, chess.WHITE)) + len(board.pieces(piece_type, chess.BLACK))
        non_pawn_material += count * PIECE_VALUES[piece_type]
        minors_majors += count
        if piece_type == chess.QUEEN:
            queens = count

    if non_pawn_material <= 2600 or (queens == 0 and minors_majors <= 4):
        return "endgame"
    if ply <= 24 and minors_majors >= 10:
        return "opening"
    return "middlegame"


def _detect_fork(board_after_move: chess.Board, target_sq: chess.Square, attacker_color: chess.Color) -> Optional[Dict[str, Any]]:
    piece = board_after_move.piece_at(target_sq)
    if not piece:
        return None
    attacks = board_after_move.attacks(target_sq)
    enemy_color = not attacker_color
    valuable_targets: List[chess.Square] = []
    for sq in attacks:
        victim = board_after_move.piece_at(sq)
        if not victim or victim.color != enemy_color:
            continue
        if victim.piece_type == chess.KING or PIECE_VALUES[victim.piece_type] > PIECE_VALUES[piece.piece_type]:
            valuable_targets.append(sq)
        elif not board_after_move.is_attacked_by(enemy_color, sq):
            valuable_targets.append(sq)

    if len(valuable_targets) >= 2:
        return {
            "motif": "fork",
            "from_sq": chess.square_name(target_sq),
            "targets": [chess.square_name(s) for s in valuable_targets[:2]],
            "piece": PIECE_NAMES[piece.piece_type],
        }
    return None


def _detect_pin_or_skewer(board: chess.Board, mover_color: chess.Color) -> Optional[Dict[str, Any]]:
    """Detect absolute pins against the opponent king or slider rays aligned with two pieces."""
    enemy_color = not mover_color
    enemy_king_sq = board.king(enemy_color)
    if enemy_king_sq is not None:
        for sq, piece in board.piece_map().items():
            if piece.color == enemy_color and piece.piece_type != chess.KING:
                if board.is_pinned(enemy_color, sq):
                    return {
                        "motif": "pin",
                        "pinned_sq": chess.square_name(sq),
                        "king_sq": chess.square_name(enemy_king_sq),
                        "piece": PIECE_NAMES[piece.piece_type],
                    }

    # Check skewer: sliding piece attacks a high-value enemy piece with another piece behind on same ray
    for sq, piece in board.piece_map().items():
        if piece.color != mover_color or piece.piece_type not in (chess.BISHOP, chess.ROOK, chess.QUEEN):
            continue
        for victim_sq in board.attacks(sq):
            victim = board.piece_at(victim_sq)
            if not victim or victim.color != enemy_color:
                continue
            if PIECE_VALUES[victim.piece_type] < 500:
                continue
            ray = chess.ray(sq, victim_sq)
            if not ray:
                continue
            beyond = chess.between(sq, victim_sq) ^ ray
            # Walk along the ray beyond victim_sq
            df = chess.square_file(victim_sq) - chess.square_file(sq)
            dr = chess.square_rank(victim_sq) - chess.square_rank(sq)
            step_f = (1 if df > 0 else (-1 if df < 0 else 0))
            step_r = (1 if dr > 0 else (-1 if dr < 0 else 0))
            cf = chess.square_file(victim_sq) + step_f
            cr = chess.square_rank(victim_sq) + step_r
            while 0 <= cf <= 7 and 0 <= cr <= 7:
                behind_sq = chess.square(cf, cr)
                behind_piece = board.piece_at(behind_sq)
                if behind_piece:
                    if behind_piece.color == enemy_color and PIECE_VALUES[behind_piece.piece_type] >= 300:
                        return {
                            "motif": "skewer",
                            "from_sq": chess.square_name(sq),
                            "front_sq": chess.square_name(victim_sq),
                            "back_sq": chess.square_name(behind_sq),
                        }
                    break
                cf += step_f
                cr += step_r
    return None


def _detect_back_rank_weakness(board: chess.Board, defender_color: chess.Color) -> Optional[Dict[str, Any]]:
    king_sq = board.king(defender_color)
    if king_sq is None:
        return None
    back_rank = 0 if defender_color == chess.WHITE else 7
    if chess.square_rank(king_sq) != back_rank:
        return None

    # Check if king has no flight squares on the second rank
    second_rank = 1 if defender_color == chess.WHITE else 6
    kf = chess.square_file(king_sq)
    has_luft = False
    for df in (-1, 0, 1):
        nf = kf + df
        if 0 <= nf <= 7:
            sq = chess.square(nf, second_rank)
            occupant = board.piece_at(sq)
            if occupant is None and not board.is_attacked_by(not defender_color, sq):
                has_luft = True
                break
    if not has_luft:
        return {
            "motif": "back_rank_weakness",
            "king_sq": chess.square_name(king_sq),
        }
    return None


def _detect_hanging_pieces(board: chess.Board, color: chess.Color) -> List[Dict[str, Any]]:
    """Find pieces belonging to `color` that are attacked and undefended (or attacked by lesser piece)."""
    enemy = not color
    hanging: List[Dict[str, Any]] = []
    for sq, piece in board.piece_map().items():
        if piece.color != color or piece.piece_type == chess.KING:
            continue
        attackers = board.attackers(enemy, sq)
        if not attackers:
            continue
        defenders = board.attackers(color, sq)
        min_attacker_val = min(PIECE_VALUES[board.piece_at(a).piece_type] for a in attackers if board.piece_at(a))
        if not defenders or min_attacker_val < PIECE_VALUES[piece.piece_type]:
            hanging.append(
                {
                    "motif": "hanging_piece",
                    "square": chess.square_name(sq),
                    "piece": PIECE_NAMES[piece.piece_type],
                }
            )
    return hanging


def _detect_king_safety_flags(board: chess.Board, mover_color: chess.Color) -> List[str]:
    flags: List[str] = []
    king_sq = board.king(mover_color)
    if king_sq is None:
        return flags
    back_rank = 0 if mover_color == chess.WHITE else 7
    king_file = chess.square_file(king_sq)

    # Uncastled king in middlegame on e-file
    if chess.square_rank(king_sq) == back_rank and king_file == 4 and board.fullmove_number >= 10:
        flags.append("uncastled_king")

    # Missing pawn shield in front of castled king
    if king_file in (0, 1, 2, 5, 6, 7):
        shield_rank = 1 if mover_color == chess.WHITE else 6
        missing = 0
        for df in (-1, 0, 1):
            nf = king_file + df
            if 0 <= nf <= 7:
                p = board.piece_at(chess.square(nf, shield_rank))
                if not p or p.piece_type != chess.PAWN or p.color != mover_color:
                    missing += 1
        if missing >= 2:
            flags.append("compromised_pawn_shield")

    if _detect_back_rank_weakness(board, mover_color):
        flags.append("back_rank_vulnerability")

    return flags


def analyze_position_signals(
    fen_before: str,
    played_uci: str,
    best_uci: Optional[str],
    pv_uci: Optional[List[str]] = None,
    ply: int = 1,
    mate_score_before: Optional[int] = None,
    is_time_pressure: bool = False,
) -> Dict[str, Any]:
    """
    Deterministically inspect the position before, after the played move, and along the engine PV
    to produce verifiable tactical motifs, positional flags, and board arrows/highlights.
    """
    board_before = chess.Board(fen_before)
    mover_color = board_before.turn
    enemy_color = not mover_color
    phase = classify_phase(board_before, ply)

    tactical_motifs: List[str] = []
    arrows: List[Dict[str, str]] = []
    highlights: List[str] = []

    played_move = chess.Move.from_uci(played_uci)
    board_after_played = board_before.copy()
    if played_move in board_after_played.legal_moves:
        board_after_played.push(played_move)

    # 1. Check missed mate
    if mate_score_before is not None and (
        (mover_color == chess.WHITE and mate_score_before > 0)
        or (mover_color == chess.BLACK and mate_score_before < 0)
    ):
        tactical_motifs.append("missed_mate")

    # 2. Check what the best move / engine PV achieves
    if best_uci:
        try:
            best_move = chess.Move.from_uci(best_uci)
            if best_move in board_before.legal_moves:
                board_after_best = board_before.copy()
                is_capture = board_before.is_capture(best_move)
                board_after_best.push(best_move)

                if board_after_best.is_check():
                    tactical_motifs.append("missed_check")

                fork_info = _detect_fork(board_after_best, best_move.to_square, mover_color)
                if fork_info:
                    tactical_motifs.append("fork")
                    for t in fork_info["targets"]:
                        arrows.append({"from": fork_info["from_sq"], "to": t, "color": "rgba(245, 158, 11, 0.85)"})
                        highlights.append(t)

                pin_skewer = _detect_pin_or_skewer(board_after_best, mover_color) or _detect_pin_or_skewer(board_before, mover_color)
                if pin_skewer:
                    tactical_motifs.append(pin_skewer["motif"])
                    if "pinned_sq" in pin_skewer:
                        highlights.append(pin_skewer["pinned_sq"])
                    if "from_sq" in pin_skewer and "back_sq" in pin_skewer:
                        arrows.append({"from": pin_skewer["from_sq"], "to": pin_skewer["back_sq"], "color": "rgba(245, 158, 11, 0.85)"})

                # Discovered attack check: pieces along vacated square
                if is_capture and not board_before.is_capture(played_move):
                    tactical_motifs.append("missed_capture")

                # Check opponent hanging pieces that best move targeted
                hanging_enemy = _detect_hanging_pieces(board_before, enemy_color)
                if hanging_enemy and (
                    is_capture or any(chess.square_name(best_move.to_square) == h["square"] for h in hanging_enemy) or not tactical_motifs
                ):
                    tactical_motifs.append("hanging_piece")
                    highlights.append(hanging_enemy[0]["square"])
        except ValueError:
            pass

    # 3. Check what the played move allowed (opponent refutation / hanging pieces)
    hanging_own = _detect_hanging_pieces(board_after_played, mover_color)
    if hanging_own:
        tactical_motifs.append("hanging_piece")
        highlights.append(hanging_own[0]["square"])

    if pv_uci and len(pv_uci) >= 1:
        # Look at opponent's first reply after our played move or best line threats
        opp_pin = _detect_pin_or_skewer(board_after_played, enemy_color)
        if opp_pin:
            tactical_motifs.append(opp_pin["motif"])
            if "pinned_sq" in opp_pin:
                highlights.append(opp_pin["pinned_sq"])

    # Check if played move walked into a fork on the next ply
    for opp_move in board_after_played.legal_moves:
        if board_after_played.is_capture(opp_move) or board_after_played.gives_check(opp_move):
            test_b = board_after_played.copy()
            test_b.push(opp_move)
            opp_fork = _detect_fork(test_b, opp_move.to_square, enemy_color)
            if opp_fork:
                tactical_motifs.append("fork")
                arrows.append({"from": chess.square_name(opp_move.from_square), "to": chess.square_name(opp_move.to_square), "color": "rgba(239, 68, 68, 0.8)"})
                highlights.extend(opp_fork["targets"])
                break

    # 4. Positional & King Safety flags
    positional_flags = _detect_king_safety_flags(board_after_played, mover_color)
    if "back_rank_vulnerability" in positional_flags:
        tactical_motifs.append("back_rank_weakness")
        ksq = board_after_played.king(mover_color)
        if ksq is not None:
            highlights.append(chess.square_name(ksq))

    # Deduplicate motifs while preserving order
    tactical_motifs = list(dict.fromkeys(tactical_motifs))
    positional_flags = list(dict.fromkeys(positional_flags))
    highlights = list(dict.fromkeys(highlights))

    # Ensure at least one clean non-spoiling highlight square (threatened piece or played destination)
    if not highlights:
        highlights.append(chess.square_name(played_move.to_square))
    if not arrows:
        arrows.append(
            {
                "from": chess.square_name(played_move.from_square),
                "to": chess.square_name(played_move.to_square),
                "color": "rgba(239, 68, 68, 0.75)",
            }
        )

    # Top-level classification aligned with the 6-axis Chess DNA
    if is_time_pressure and not tactical_motifs:
        classification = "time_pressure"
    elif "back_rank_weakness" in tactical_motifs or "compromised_pawn_shield" in positional_flags or "uncastled_king" in positional_flags:
        classification = "king_safety"
    elif tactical_motifs:
        classification = "tactical"
    elif phase == "opening":
        classification = "opening"
    elif phase == "endgame":
        classification = "endgame"
    else:
        classification = "strategic"

    sub_classification = tactical_motifs[0] if tactical_motifs else (positional_flags[0] if positional_flags else f"{phase}_precision")

    return {
        "phase": phase,
        "tactical_motifs": tactical_motifs,
        "positional_flags": positional_flags,
        "classification": classification,
        "sub_classification": sub_classification,
        "board_annotations": {
            "arrows": arrows[:4],
            "highlights": highlights[:4],
        },
    }

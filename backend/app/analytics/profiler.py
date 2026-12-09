import logging
from collections import Counter
from typing import Any, Dict, List

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session

from app.models.chess_models import Game, GameAnalysis, GameMove, Mistake
from app.models.player_models import PlayerProfile, Repertoire

logger = logging.getLogger(__name__)

PIECE_MAP = {"K": 6, "Q": 5, "R": 4, "B": 3, "N": 2}


def _piece_code_from_san(san: str) -> int:
    if not san:
        return 1
    first = san[0]
    return PIECE_MAP.get(first, 1)


def _score_from_loss(losses: List[float], default: float = 55.0) -> float:
    """Convert average win-probability loss (0..100) into a 0..100 strength score."""
    if not losses:
        return default
    mean_loss = float(np.mean(losses))
    # 0% loss -> 98 strength; 15% average loss -> ~45 strength
    score = 98.0 - (mean_loss * 3.5)
    return round(max(10.0, min(99.0, score)), 1)


def recompute_player_dna(db: Session, user_id: str) -> PlayerProfile:
    """
    Recompute the player's 6-axis Cognitive Chess DNA, Tilt Index, Clock-Pressure Ratio,
    and Scikit-Learn behavioral anomaly clusters across all completed games.
    """
    profile = db.query(PlayerProfile).filter(PlayerProfile.user_id == user_id).first()
    if not profile:
        profile = PlayerProfile(user_id=user_id)
        db.add(profile)

    games = (
        db.query(Game)
        .join(GameAnalysis, Game.id == GameAnalysis.game_id)
        .filter(Game.owner_id == user_id, GameAnalysis.status == "completed")
        .order_by(Game.created_at.asc())
        .all()
    )

    if not games:
        db.commit()
        return profile

    opening_losses: List[float] = []
    middlegame_losses: List[float] = []
    endgame_losses: List[float] = []
    tactical_penalties: List[float] = []
    king_safety_penalties: List[float] = []

    pressure_moves = 0
    pressure_blunders = 0
    normal_moves = 0
    normal_blunders = 0

    cascade_opportunities = 0
    cascade_blunders = 0
    baseline_move_count = 0
    baseline_blunder_count = 0

    motif_counter: Counter = Counter()
    feature_rows: List[List[float]] = []
    feature_meta: List[Dict[str, Any]] = []

    accuracies: List[float] = []
    acpls: List[float] = []
    rating_history: List[Dict[str, Any]] = []
    running_rating = 1200

    for idx, game in enumerate(games[-30:]):
        analysis = game.analysis
        if analysis:
            # Determine which side the user most likely played (fallback white if unknown)
            avg_acc = analysis.white_accuracy or game.accuracy or 70.0
            avg_acpl = analysis.white_acpl or 40
            if analysis.black_accuracy and not analysis.white_accuracy:
                avg_acc = analysis.black_accuracy
            accuracies.append(avg_acc)
            acpls.append(float(avg_acpl))

            # Estimate longitudinal rating trajectory from game accuracy & ACPL
            delta = int(round((avg_acc - 68.0) * 0.6))
            running_rating = max(400, min(2800, running_rating + delta))
            rating_history.append(
                {
                    "game_id": game.id,
                    "label": f"G{idx + 1}",
                    "accuracy": round(avg_acc, 1),
                    "acpl": int(avg_acpl),
                    "rating_estimate": running_rating,
                }
            )

        moves = sorted(game.moves, key=lambda m: m.ply)
        last_error_ply = -99

        for m in moves:
            loss = float(m.win_prob_loss or 0.0)
            phase = m.phase or "middlegame"
            is_blunder_or_mistake = m.quality in ("blunder", "mistake") or loss >= 10.0

            if phase == "opening":
                opening_losses.append(loss)
            elif phase == "endgame":
                endgame_losses.append(loss)
            else:
                middlegame_losses.append(loss)

            if m.is_time_pressure:
                pressure_moves += 1
                if is_blunder_or_mistake:
                    pressure_blunders += 1
            else:
                normal_moves += 1
                if is_blunder_or_mistake:
                    normal_blunders += 1

            baseline_move_count += 1
            if is_blunder_or_mistake:
                baseline_blunder_count += 1

            if 1 <= (m.ply - last_error_ply) <= 6:
                cascade_opportunities += 1
                if is_blunder_or_mistake:
                    cascade_blunders += 1

            if is_blunder_or_mistake:
                last_error_ply = m.ply

            if m.mistake:
                motifs = m.mistake.tactical_motifs or []
                for motif in motifs:
                    motif_counter[motif] += 1
                if motifs or m.mistake.classification == "tactical":
                    tactical_penalties.append(loss)
                if m.mistake.classification == "king_safety" or (m.mistake.positional_flags and len(m.mistake.positional_flags) > 0):
                    king_safety_penalties.append(loss)

                phase_num = {"opening": 0.0, "middlegame": 1.0, "endgame": 2.0}.get(phase, 1.0)
                clk_val = float(m.clock_time if m.clock_time is not None else 300.0)
                feature_rows.append(
                    [
                        phase_num,
                        float(m.win_prob_before or 50.0),
                        clk_val,
                        float(_piece_code_from_san(m.san)),
                        loss,
                    ]
                )
                feature_meta.append(
                    {
                        "phase": phase,
                        "piece": _piece_code_from_san(m.san),
                        "loss": loss,
                        "is_pressure": bool(m.is_time_pressure),
                        "motif": motifs[0] if motifs else (m.mistake.sub_classification or "precision"),
                    }
                )

    # 6-Axis Strength Scores (0..100)
    tactical_score = _score_from_loss(tactical_penalties, default=65.0)
    opening_score = _score_from_loss(opening_losses, default=65.0)
    middlegame_score = _score_from_loss(middlegame_losses, default=62.0)
    endgame_score = _score_from_loss(endgame_losses, default=60.0)
    king_safety_score = _score_from_loss(king_safety_penalties, default=68.0)

    # Time management score based on pressure blunder ratio
    normal_rate = (normal_blunders / normal_moves) if normal_moves > 0 else 0.05
    pressure_rate = (pressure_blunders / pressure_moves) if pressure_moves > 0 else normal_rate
    clock_ratio = round(pressure_rate / max(0.02, normal_rate), 2) if pressure_moves > 0 else 1.0
    time_score = round(max(15.0, min(98.0, 90.0 - (clock_ratio - 1.0) * 20.0 - pressure_rate * 80.0)), 1)

    # Tilt cascade multiplier
    baseline_rate = (baseline_blunder_count / baseline_move_count) if baseline_move_count > 0 else 0.05
    cascade_rate = (cascade_blunders / cascade_opportunities) if cascade_opportunities > 0 else baseline_rate
    tilt_index = round(cascade_rate / max(0.02, baseline_rate), 2) if cascade_opportunities >= 3 else 1.0

    # Behavioral clustering using Scikit-Learn KMeans
    triggers: List[Dict[str, Any]] = []
    if tilt_index >= 1.4 and cascade_blunders > 0:
        triggers.append(
            {
                "type": "tilt_cascade",
                "title": "Tilt Cascade Alert",
                "severity": "high" if tilt_index >= 2.0 else "medium",
                "detail": f"You blunder {tilt_index}x more often within 3 moves after making an earlier mistake.",
            }
        )
    if clock_ratio >= 1.5 and pressure_blunders > 0:
        triggers.append(
            {
                "type": "clock_pressure",
                "title": "Time-Trouble Vulnerability",
                "severity": "high" if clock_ratio >= 2.2 else "medium",
                "detail": f"Your error rate spikes {clock_ratio}x when your clock drops below 90 seconds.",
            }
        )

    if motif_counter:
        top_motif, count = motif_counter.most_common(1)[0]
        triggers.append(
            {
                "type": "tactical_blindspot",
                "title": f"Recurring Blindspot: {top_motif.replace('_', ' ').title()}",
                "severity": "high" if count >= 3 else "medium",
                "detail": f"Detected {count} times across your analyzed games. Prioritized in your Shadow Replay queue.",
            }
        )

    clusters_summary: List[Dict[str, Any]] = []
    if len(feature_rows) >= 6:
        try:
            X = np.array(feature_rows, dtype=float)
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            n_clusters = min(3, len(feature_rows) // 2)
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            labels = kmeans.fit_predict(X_scaled)

            for cid in range(n_clusters):
                indices = [i for i, lbl in enumerate(labels) if lbl == cid]
                if not indices:
                    continue
                cluster_items = [feature_meta[i] for i in indices]
                dominant_phase = Counter(item["phase"] for item in cluster_items).most_common(1)[0][0]
                dominant_motif = Counter(item["motif"] for item in cluster_items).most_common(1)[0][0]
                avg_loss = round(float(np.mean([item["loss"] for item in cluster_items])), 1)
                clusters_summary.append(
                    {
                        "cluster_id": cid,
                        "count": len(indices),
                        "dominant_phase": dominant_phase,
                        "dominant_motif": dominant_motif,
                        "avg_win_prob_loss": avg_loss,
                    }
                )
            clusters_summary.sort(key=lambda c: c["avg_win_prob_loss"], reverse=True)
            if clusters_summary:
                worst = clusters_summary[0]
                triggers.append(
                    {
                        "type": "ml_cluster",
                        "title": f"ML Pattern Cluster: {worst['dominant_phase'].title()} {worst['dominant_motif'].replace('_', ' ').title()}",
                        "severity": "medium",
                        "detail": f"K-Means grouped {worst['count']} errors in {worst['dominant_phase']} positions averaging {worst['avg_win_prob_loss']}% win-chance loss.",
                    }
                )
        except Exception as exc:
            logger.warning(f"Behavioral clustering skipped: {exc}")

    # Persist to PlayerProfile
    profile.total_games_analyzed = len(games)
    profile.average_accuracy = round(float(np.mean(accuracies)), 1) if accuracies else 0.0
    profile.average_acpl = round(float(np.mean(acpls)), 1) if acpls else 0.0
    profile.rating_estimate = running_rating

    profile.tactical_vision_score = tactical_score
    profile.opening_repertoire_score = opening_score
    profile.middlegame_strategy_score = middlegame_score
    profile.endgame_conversion_score = endgame_score
    profile.king_safety_score = king_safety_score
    profile.time_management_score = time_score

    # Keep legacy weakness fields synchronized (inverse of strength)
    profile.tactics_weakness = round(100.0 - tactical_score, 1)
    profile.opening_weakness = round(100.0 - opening_score, 1)
    profile.endgame_weakness = round(100.0 - endgame_score, 1)
    profile.time_management_weakness = round(100.0 - time_score, 1)

    profile.tilt_index = tilt_index
    profile.clock_blunder_ratio = clock_ratio
    profile.rating_history_json = rating_history
    profile.behavioral_clusters_json = {
        "triggers": triggers,
        "top_motifs": dict(motif_counter.most_common(8)),
        "clusters": clusters_summary,
    }

    db.commit()
    db.refresh(profile)
    return profile

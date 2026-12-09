"""CoachMate v2 schema extensions

Revision ID: 9c4a1e2b7d10
Revises: 8e38fee86c83
Create Date: 2026-12-09 19:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9c4a1e2b7d10"
down_revision: Union[str, Sequence[str], None] = "8e38fee86c83"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema for 6-axis Chess DNA, MultiPV analysis, SM-2 puzzles, and Socratic sessions."""
    with op.batch_alter_table("player_profiles") as batch_op:
        batch_op.add_column(sa.Column("average_acpl", sa.Float(), nullable=True, server_default="0.0"))
        batch_op.add_column(sa.Column("rating_estimate", sa.Integer(), nullable=True, server_default="1200"))
        batch_op.add_column(sa.Column("tactical_vision_score", sa.Float(), nullable=True, server_default="50.0"))
        batch_op.add_column(sa.Column("opening_repertoire_score", sa.Float(), nullable=True, server_default="50.0"))
        batch_op.add_column(sa.Column("middlegame_strategy_score", sa.Float(), nullable=True, server_default="50.0"))
        batch_op.add_column(sa.Column("endgame_conversion_score", sa.Float(), nullable=True, server_default="50.0"))
        batch_op.add_column(sa.Column("king_safety_score", sa.Float(), nullable=True, server_default="50.0"))
        batch_op.add_column(sa.Column("time_management_score", sa.Float(), nullable=True, server_default="50.0"))
        batch_op.add_column(sa.Column("tilt_index", sa.Float(), nullable=True, server_default="0.0"))
        batch_op.add_column(sa.Column("clock_blunder_ratio", sa.Float(), nullable=True, server_default="1.0"))
        batch_op.add_column(sa.Column("behavioral_clusters_json", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("rating_history_json", sa.JSON(), nullable=True))

    with op.batch_alter_table("repertoires") as batch_op:
        batch_op.add_column(sa.Column("average_eval_after_12", sa.Float(), nullable=True, server_default="0.0"))
        batch_op.add_column(sa.Column("collapse_rate", sa.Float(), nullable=True, server_default="0.0"))

    with op.batch_alter_table("game_moves") as batch_op:
        batch_op.add_column(sa.Column("time_spent_sec", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("is_time_pressure", sa.Boolean(), nullable=True, server_default=sa.false()))
        batch_op.add_column(sa.Column("phase", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("mate_score", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("win_prob_before", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("win_prob_after", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("win_prob_loss", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("quality", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("multipv_json", sa.JSON(), nullable=True))

    with op.batch_alter_table("game_analyses") as batch_op:
        batch_op.add_column(sa.Column("white_accuracy", sa.Float(), nullable=True, server_default="0.0"))
        batch_op.add_column(sa.Column("black_accuracy", sa.Float(), nullable=True, server_default="0.0"))

    with op.batch_alter_table("mistakes") as batch_op:
        batch_op.add_column(sa.Column("win_prob_loss", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("best_move_san", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("tactical_motifs", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("positional_flags", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("board_annotations", sa.JSON(), nullable=True))

    with op.batch_alter_table("puzzles") as batch_op:
        batch_op.add_column(sa.Column("accepted_moves", sa.JSON(), nullable=True))
        batch_op.add_column(sa.Column("source_mistake_id", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("owner_user_id", sa.String(), nullable=True))
        batch_op.add_column(sa.Column("is_user_mistake", sa.Boolean(), nullable=True, server_default=sa.false()))
        batch_op.add_column(sa.Column("axis_tag", sa.String(), nullable=True))

    with op.batch_alter_table("puzzle_attempts") as batch_op:
        batch_op.add_column(sa.Column("ease_factor", sa.Float(), nullable=True, server_default="2.5"))
        batch_op.add_column(sa.Column("repetitions", sa.Integer(), nullable=True, server_default="0"))
        batch_op.add_column(sa.Column("interval_days", sa.Integer(), nullable=True, server_default="1"))

    with op.batch_alter_table("user_puzzle_stats") as batch_op:
        batch_op.add_column(sa.Column("streak_days", sa.Integer(), nullable=True, server_default="0"))

    op.create_table(
        "socratic_sessions",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("game_id", sa.String(), nullable=True),
        sa.Column("mistake_id", sa.String(), nullable=True),
        sa.Column("fen", sa.String(), nullable=False),
        sa.Column("played_san", sa.String(), nullable=True),
        sa.Column("best_move_uci", sa.String(), nullable=False),
        sa.Column("best_move_san", sa.String(), nullable=False),
        sa.Column("motifs_json", sa.JSON(), nullable=True),
        sa.Column("annotations_json", sa.JSON(), nullable=True),
        sa.Column("hint_level", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("status", sa.String(), nullable=True, server_default="active"),
        sa.Column("shadow_replay_unlocked", sa.Boolean(), nullable=True, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["User.id"]),
        sa.ForeignKeyConstraint(["game_id"], ["Game.id"]),
        sa.ForeignKeyConstraint(["mistake_id"], ["mistakes.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_socratic_sessions_id"), "socratic_sessions", ["id"], unique=False)
    op.create_index(op.f("ix_socratic_sessions_user_id"), "socratic_sessions", ["user_id"], unique=False)

    op.create_table(
        "socratic_turns",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("session_id", sa.String(), nullable=False),
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("candidate_move_uci", sa.String(), nullable=True),
        sa.Column("candidate_move_san", sa.String(), nullable=True),
        sa.Column("refutation_pv", sa.JSON(), nullable=True),
        sa.Column("board_annotations", sa.JSON(), nullable=True),
        sa.Column("provider", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=True),
        sa.ForeignKeyConstraint(["session_id"], ["socratic_sessions.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_socratic_turns_id"), "socratic_turns", ["id"], unique=False)
    op.create_index(op.f("ix_socratic_turns_session_id"), "socratic_turns", ["session_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_socratic_turns_session_id"), table_name="socratic_turns")
    op.drop_index(op.f("ix_socratic_turns_id"), table_name="socratic_turns")
    op.drop_table("socratic_turns")
    op.drop_index(op.f("ix_socratic_sessions_user_id"), table_name="socratic_sessions")
    op.drop_index(op.f("ix_socratic_sessions_id"), table_name="socratic_sessions")
    op.drop_table("socratic_sessions")

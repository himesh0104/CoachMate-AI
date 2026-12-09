from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
from app.core.database import Base


class Game(Base):
    __tablename__ = "Game"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column("userId", String, ForeignKey("User.id"), index=True, nullable=False)
    source = Column(String, nullable=False, default="manual")
    external_game_id = Column(String, nullable=True)
    white_player = Column(String, nullable=True)
    black_player = Column(String, nullable=True)
    white_rating = Column(Integer, nullable=True)
    black_rating = Column(Integer, nullable=True)
    result = Column(String, nullable=True)
    date_played = Column(DateTime, nullable=True)
    time_control = Column(String, nullable=True)
    opening_name = Column("opening", String, nullable=True)
    opening_code = Column(String, nullable=True)
    pgn = Column(Text, nullable=False)
    accuracy = Column(Float, nullable=True)
    created_at = Column("createdAt", DateTime(timezone=True), server_default=func.now())

    owner = relationship("User")
    analysis = relationship("GameAnalysis", back_populates="game", uselist=False, cascade="all, delete-orphan")
    moves = relationship("GameMove", back_populates="game", cascade="all, delete-orphan", order_by="GameMove.ply")


class GameMove(Base):
    __tablename__ = "game_moves"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, ForeignKey("Game.id"), index=True, nullable=False)
    ply = Column(Integer, nullable=False)
    move_number = Column(Integer, nullable=False)
    color = Column(String, nullable=False)  # w or b
    san = Column(String, nullable=False)
    uci = Column(String, nullable=False)
    fen_before = Column(String, nullable=False)
    fen_after = Column(String, nullable=False)
    clock_time = Column(Integer, nullable=True)  # remaining seconds if [%clk] present
    time_spent_sec = Column(Integer, nullable=True)
    is_time_pressure = Column(Boolean, default=False)
    phase = Column(String, nullable=True)  # opening, middlegame, endgame
    evaluation = Column(Float, nullable=True)  # pawns from White perspective
    mate_score = Column(Integer, nullable=True)
    win_prob_before = Column(Float, nullable=True)  # 0..100 for mover
    win_prob_after = Column(Float, nullable=True)  # 0..100 for mover
    win_prob_loss = Column(Float, nullable=True)
    quality = Column(String, nullable=True)  # brilliant, great, best, good, inaccuracy, mistake, blunder
    multipv_json = Column(JSON, nullable=True)  # Top candidate lines from fen_before

    game = relationship("Game", back_populates="moves")
    mistake = relationship("Mistake", back_populates="move", uselist=False, cascade="all, delete-orphan")


class GameAnalysis(Base):
    __tablename__ = "game_analyses"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    game_id = Column(String, ForeignKey("Game.id"), unique=True, index=True, nullable=False)
    status = Column(String, default="pending")  # pending, processing, completed, failed
    progress = Column(Integer, default=0)
    white_accuracy = Column(Float, default=0.0)
    black_accuracy = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Pre-computed stats
    white_inaccuracies = Column(Integer, default=0)
    white_mistakes = Column(Integer, default=0)
    white_blunders = Column(Integer, default=0)
    white_acpl = Column(Integer, default=0)  # Average centipawn loss

    black_inaccuracies = Column(Integer, default=0)
    black_mistakes = Column(Integer, default=0)
    black_blunders = Column(Integer, default=0)
    black_acpl = Column(Integer, default=0)

    game = relationship("Game", back_populates="analysis")


class Mistake(Base):
    __tablename__ = "mistakes"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    move_id = Column(String, ForeignKey("game_moves.id"), unique=True, index=True, nullable=False)
    type = Column(String, nullable=False)  # inaccuracy, mistake, blunder
    evaluation_before = Column(Float, nullable=False)
    evaluation_after = Column(Float, nullable=False)
    evaluation_loss = Column(Float, nullable=False)
    win_prob_loss = Column(Float, nullable=True)
    best_move = Column(String, nullable=False)
    best_move_san = Column(String, nullable=True)
    principal_variation = Column(JSON, nullable=True)
    depth = Column(Integer, nullable=True)
    classification = Column(String, nullable=True)  # tactical, strategic, opening, endgame, king_safety, time_pressure
    sub_classification = Column(String, nullable=True)  # primary motif e.g. fork, pin, back_rank_weakness
    tactical_motifs = Column(JSON, nullable=True)  # list of detected motif tags
    positional_flags = Column(JSON, nullable=True)  # list of king safety / structure flags
    board_annotations = Column(JSON, nullable=True)  # {"arrows": [...], "highlights": [...]}
    confidence = Column(Float, nullable=True)

    move = relationship("GameMove", back_populates="mistake")

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models.puzzle_models import Puzzle
from app.models.learning_models import Course, Lesson


SEED_PUZZLES = [
    {
        "id": "00001",
        "fen": "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
        "moves": "c4f7 e8f7 f3e5 f7g8",
        "accepted_moves": ["c4f7"],
        "rating": 1200,
        "themes": "sacrifice fork short",
        "axis_tag": "tactical_vision",
    },
    {
        "id": "00002",
        "fen": "4r1k1/1p3ppp/p7/3p4/8/1P1R4/P4PPP/2qQ2K1 b - - 2 24",
        "moves": "e8e1 d1e1 c1e1",
        "accepted_moves": ["e8e1"],
        "rating": 1100,
        "themes": "backRankMate mate mateIn2 short",
        "axis_tag": "king_safety",
    },
    {
        "id": "00003",
        "fen": "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4",
        "moves": "h5f7",
        "accepted_moves": ["h5f7"],
        "rating": 900,
        "themes": "mate mateIn1 opening",
        "axis_tag": "opening_repertoire",
    },
    {
        "id": "00004",
        "fen": "6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1",
        "moves": "d1d8",
        "accepted_moves": ["d1d8"],
        "rating": 950,
        "themes": "backRankMate mate mateIn1 endgame",
        "axis_tag": "endgame_conversion",
    },
    {
        "id": "00005",
        "fen": "r2q1rk1/ppp2ppp/2n1bn2/2b1p3/4P3/2NP1N2/PPP1BPPP/R1BQ1RK1 w - - 0 8",
        "moves": "c1g5",
        "accepted_moves": ["c1g5", "c3a4"],
        "rating": 1300,
        "themes": "pin middlegame strategy",
        "axis_tag": "middlegame_strategy",
    },
]


def seed():
    db = SessionLocal()
    try:
        added = 0
        for pdata in SEED_PUZZLES:
            existing = db.query(Puzzle).filter(Puzzle.id == pdata["id"]).first()
            if existing:
                if not existing.accepted_moves:
                    existing.accepted_moves = pdata["accepted_moves"]
                if not existing.axis_tag:
                    existing.axis_tag = pdata["axis_tag"]
            else:
                db.add(Puzzle(**pdata))
                added += 1

        if db.query(Course).count() == 0:
            course = Course(
                id="course-tactical-foundations",
                title="Tactical Pattern Recognition",
                description="Master forks, pins, skewers, and back-rank combinations.",
                category="tactics",
                difficulty=2,
            )
            db.add(course)
            db.flush()
            db.add(
                Lesson(
                    id="lesson-forks-1",
                    course_id=course.id,
                    title="Double Attacks & Knight Forks",
                    content=(
                        "### Double Attacks & Forks\n\n"
                        "A **fork** attacks two undefended or higher-value targets simultaneously.\n\n"
                        "- Always scan for checks and captures first.\n"
                        "- Look for loose pieces on the same rank, file, or knight-jump geometry.\n"
                    ),
                    fen_position="r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
                    order=0,
                    is_generative=False,
                )
            )

        db.commit()
        print(f"Seed complete (added {added} new puzzles).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()

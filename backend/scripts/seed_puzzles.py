import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models.puzzle_models import Puzzle

def seed():
    db = SessionLocal()
    
    if db.query(Puzzle).count() > 0:
        print("Puzzles already seeded.")
        return
        
    puzzles = [
        Puzzle(
            id="00001",
            fen="r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/2N2N2/PPPP1PPP/R1BQK2R w KQkq - 6 5",
            moves="c4f7 e8f7 f3e5 f7g8",
            rating=1200,
            themes="sacrifice fork short"
        ),
        Puzzle(
            id="00002",
            fen="4r1k1/1p3ppp/p7/3p4/8/1P1R4/P4PPP/2qQ2K1 b - - 2 24",
            moves="e8e1 d1e1 c1e1",
            rating=1100,
            themes="backRankMate mate mateIn2 short"
        )
    ]
    
    for p in puzzles:
        db.add(p)
        
    db.commit()
    print("Successfully seeded puzzles.")

if __name__ == "__main__":
    seed()

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models.learning_models import Course, Lesson

def seed():
    db = SessionLocal()
    
    # Check if courses already exist
    if db.query(Course).count() > 0:
        print("Courses already seeded.")
        return
        
    course1 = Course(
        title="Mastering the Endgame",
        description="Learn fundamental endgame principles to convert advantages into wins.",
        category="endgames",
        difficulty=3
    )
    db.add(course1)
    db.flush()
    
    lesson1 = Lesson(
        course_id=course1.id,
        title="King and Pawn vs King",
        content="""# The Opposition
The concept of the opposition is critical in King and Pawn endings.
If you have the opposition, you can control the enemy king.

Try to promote your pawn in this position!
""",
        fen_position="8/8/8/8/4k3/4P3/4K3/8 w - - 0 1",
        order=0
    )
    
    lesson2 = Lesson(
        course_id=course1.id,
        title="Lucena Position",
        content="""# Lucena Position
This is the most important Rook and Pawn ending. 
The strategy is to build a "bridge" to protect your King from checks.
""",
        fen_position="1K6/1P1k4/8/8/8/8/8/2R5 w - - 0 1",
        order=1
    )
    
    db.add(lesson1)
    db.add(lesson2)
    db.commit()
    print("Successfully seeded learning content.")

if __name__ == "__main__":
    seed()

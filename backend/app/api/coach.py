from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.models.coach_models import CoachStudent, Homework
from app.models.player_models import PlayerProfile
import datetime

router = APIRouter()

@router.get("/students")
def get_students(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Students belonging to this coach
    relations = db.query(CoachStudent).filter(CoachStudent.coach_id == current_user.id).all()
    
    students_data = []
    for rel in relations:
        student = rel.student
        profile = db.query(PlayerProfile).filter(PlayerProfile.user_id == student.id).first()
        students_data.append({
            "id": student.id,
            "username": student.username,
            "status": rel.status,
            "stats": {
                "games_analyzed": profile.total_games_analyzed if profile else 0,
                "tactics_weakness": profile.tactics_weakness if profile else 0,
                "endgame_weakness": profile.endgame_weakness if profile else 0,
            }
        })
    
    return students_data

@router.post("/homework")
def assign_homework(
    student_id: str,
    item_type: str,
    item_id: str,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # Verify relationship
    rel = db.query(CoachStudent).filter(
        CoachStudent.coach_id == current_user.id,
        CoachStudent.student_id == student_id
    ).first()
    
    if not rel:
        raise HTTPException(status_code=403, detail="Not authorized to assign homework to this student")
        
    homework = Homework(
        coach_id=current_user.id,
        student_id=student_id,
        item_type=item_type,
        item_id=item_id
    )
    
    db.add(homework)
    db.commit()
    
    return {"message": "Homework assigned successfully"}

@router.get("/my-homework")
def get_my_homework(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    homeworks = db.query(Homework).filter(Homework.student_id == current_user.id).all()
    return [{
        "id": h.id,
        "coach_name": h.coach.username,
        "item_type": h.item_type,
        "item_id": h.item_id,
        "status": h.status,
        "created_at": h.created_at
    } for h in homeworks]

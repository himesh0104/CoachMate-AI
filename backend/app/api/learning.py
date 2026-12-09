from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.models.learning_models import Course, Lesson, UserLessonProgress

router = APIRouter()

@router.get("/courses")
def get_courses(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    courses = db.query(Course).all()
    # Simple list of courses. Real implementation would join progress.
    return courses

@router.get("/courses/{course_id}")
def get_course(course_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
        
    # include lessons
    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "category": course.category,
        "difficulty": course.difficulty,
        "lessons": [
            {
                "id": l.id,
                "title": l.title,
                "order": l.order,
                "is_generative": l.is_generative,
            } for l in course.lessons
        ]
    }

@router.get("/lessons/{lesson_id}")
def get_lesson(lesson_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
        
    progress = db.query(UserLessonProgress).filter(
        UserLessonProgress.user_id == current_user.id,
        UserLessonProgress.lesson_id == lesson_id
    ).first()
    
    return {
        "id": lesson.id,
        "title": lesson.title,
        "content": lesson.content,
        "fen_position": lesson.fen_position,
        "is_generative": lesson.is_generative,
        "progress": {
            "completed": progress.completed if progress else False,
            "score": progress.score if progress else 0
        }
    }

@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(lesson_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    progress = db.query(UserLessonProgress).filter(
        UserLessonProgress.user_id == current_user.id,
        UserLessonProgress.lesson_id == lesson_id
    ).first()
    
    if not progress:
        progress = UserLessonProgress(
            user_id=current_user.id,
            lesson_id=lesson_id,
            completed=True,
            score=100
        )
        db.add(progress)
    else:
        progress.completed = True
        
    db.commit()
    return {"message": "Lesson marked as completed"}

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.api.deps import get_current_user, get_db
from app.models.user import User

router = APIRouter()

@router.post("/upgrade")
def upgrade_to_pro(
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # Mocking Stripe checkout success
    current_user.tier = "pro"
    db.commit()
    
    return {"message": "Successfully upgraded to Pro tier!", "tier": current_user.tier}

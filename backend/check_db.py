import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal
from app.models.user import User

def check():
    db = SessionLocal()
    try:
        users = db.query(User).all()
        print(f"Success! Found {len(users)} users.")
        for u in users:
            print(u.username, getattr(u, 'tier', 'No tier'))
    except Exception as e:
        print("Error:", e)
    finally:
        db.close()

if __name__ == "__main__":
    check()

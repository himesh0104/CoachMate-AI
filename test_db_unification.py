import sqlite3

def verify():
    conn = sqlite3.connect('frontend/prisma/dev.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall()]
    
    assert 'User' in tables
    assert 'Game' in tables
    assert 'users' not in tables
    assert 'games' not in tables
    
    print("SUCCESS: Only unified User and Game tables exist.")

if __name__ == '__main__':
    verify()

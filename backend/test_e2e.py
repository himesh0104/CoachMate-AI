import requests
import time
import sys

BASE_URL = "http://localhost:8000"

def log(msg):
    print(f"[*] {msg}")

def run_tests():
    # 1. Register User
    log("Registering user...")
    user_data = {
        "email": "test_user_new@example.com",
        "username": "test_user_new",
        "password": "password123",
        "display_name": "Test User",
        "role": "player"
    }
    r = requests.post(f"{BASE_URL}/api/auth/register", json=user_data)
    if r.status_code == 400 and "already exists" in r.text:
        log("User already exists, proceeding to login...")
    elif r.status_code != 200:
        log(f"Registration failed: {r.status_code} {r.text}")
        sys.exit(1)
    else:
        log("Registration successful.")

    # 2. Login
    log("Logging in...")
    login_data = {
        "username": "test_user_new",
        "password": "password123"
    }
    r = requests.post(f"{BASE_URL}/api/auth/login", data=login_data)
    if r.status_code != 200:
        log(f"Login failed: {r.status_code} {r.text}")
        sys.exit(1)
    
    token = r.json().get("access_token")
    headers = {"Authorization": f"Bearer {token}"}
    log("Login successful.")

    # 3. Import PGN
    log("Importing PGN...")
    pgn_data = """[Event "FIDE World Cup 2017"]
[Site "Tbilisi GEO"]
[Date "2017.09.09"]
[Round "4.1"]
[White "Carlsen,M"]
[Black "Bu Xiangzhi"]
[Result "0-1"]
[WhiteElo "2827"]
[BlackElo "2710"]
[EventDate "2017.09.03"]
[ECO "C55"]

1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6 4. d3 h6 5. O-O d6 6. c3 g6 7. Re1 Bg7 8. h3 O-O 9. Nbd2 Kh7 10. Nf1 Ng8 11. d4 exd4 12. cxd4 f5 13. e5 dxe5 14. dxe5 Qxd1 15. Rxd1 Nxe5 16. Nxe5 Bxe5 17. Re1 Bd6 18. Bd2 Bd7 19. Bc3 Rae8 20. Nd2 b5 21. Bb3 b4 22. Bd4 a5 23. Nc4 a4 24. Nxd6 Rxe1+ 25. Rxe1 cxd6 26. Bc4 Rc8 27. b3 Bc6 28. Re6 d5 29. Ba6 Rc7 30. Bb6 axb3 31. axb3 Bd7 32. Rd6 Rc1+ 33. Kh2 Bc6 34. Be3 Rc3 35. Bd2 Rc2 36. Bxb4 d4 37. Kg1 Rc1+ 38. Kh2 Rc2 39. Kg1 Rc1+ 40. Bf1 Bb5 0-1"""
    
    r = requests.post(f"{BASE_URL}/api/chess/import_game", json={"pgn": pgn_data, "source": "uploaded_pgn"}, headers=headers)
    if r.status_code != 200:
        log(f"Import failed: {r.status_code} {r.text}")
        sys.exit(1)
        
    game_id = r.json().get("game_id")
    log(f"Import successful. Game ID: {game_id}")

    # 4. Wait for analysis
    log("Waiting for analysis to complete...")
    for i in range(10):
        r = requests.get(f"{BASE_URL}/api/chess/{game_id}", headers=headers)
        if r.status_code == 200:
            analysis = r.json().get("analysis")
            if analysis and analysis.get("status") == "completed":
                log("Analysis complete!")
                print(analysis)
                break
            else:
                status = analysis.get("status") if analysis else "none"
                log(f"Analysis status: {status}. Waiting...")
        else:
            log(f"Failed to get game status: {r.text}")
        time.sleep(2)
    else:
        log("Analysis did not complete in time.")

if __name__ == "__main__":
    run_tests()

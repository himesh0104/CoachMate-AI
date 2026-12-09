import httpx
import time
import sys

BASE_URL = "http://localhost:8000/api"

def log(msg):
    print(f"[*] {msg}")

def run_tests():
    report = {"WORKING": [], "BROKEN": [], "NOT_TESTABLE": []}
    
    with httpx.Client() as client:
        # 1. Registration & Login
        try:
            log("Testing Registration...")
            user_data = {
                "email": "e2e_user@example.com",
                "username": "e2e_user",
                "password": "password123",
                "display_name": "E2E User",
                "role": "player"
            }
            r = client.post(f"{BASE_URL}/auth/register", json=user_data)
            if r.status_code == 400 and "already exists" in r.text:
                log("User already exists, proceeding to login...")
            elif r.status_code != 200:
                report["BROKEN"].append(f"Registration failed: {r.status_code} {r.text}")
            else:
                report["WORKING"].append("Registration")
                log("Registration successful.")

            log("Testing Login...")
            login_data = {
                "username": "e2e_user",
                "password": "password123"
            }
            r = client.post(f"{BASE_URL}/auth/login", data=login_data)
            if r.status_code != 200:
                report["BROKEN"].append(f"Login failed: {r.status_code} {r.text}")
                token = None
            else:
                report["WORKING"].append("Login")
                token = r.json().get("access_token")
                log("Login successful.")

            if not token:
                print(report)
                return

            headers = {"Authorization": f"Bearer {token}"}

            # 2. Dashboard (Profile)
            log("Testing Dashboard (Profile)...")
            r = client.get(f"{BASE_URL}/profile/", headers=headers)
            if r.status_code == 200:
                report["WORKING"].append("Dashboard (Profile load)")
                log("Profile loaded.")
            else:
                report["BROKEN"].append(f"Dashboard failed: {r.status_code} {r.text}")

            # 3. PGN Import
            log("Testing PGN Import...")
            pgn_data = """[Event "FIDE World Cup 2017"]\n[White "Carlsen,M"]\n[Black "Bu Xiangzhi"]\n[Result "0-1"]\n\n1. e4 e5 0-1"""
            r = client.post(f"{BASE_URL}/chess/import_game", json={"pgn": pgn_data, "source": "uploaded_pgn"}, headers=headers)
            if r.status_code == 200:
                report["WORKING"].append("PGN Import")
                game_id = r.json().get("game_id")
                log(f"Imported Game ID: {game_id}")
                
                # 4. Chess Analysis
                log("Testing Chess Analysis...")
                for i in range(10):
                    r_game = client.get(f"{BASE_URL}/chess/{game_id}", headers=headers)
                    if r_game.status_code == 200:
                        analysis = r_game.json().get("analysis")
                        if analysis and analysis.get("status") == "completed":
                            report["WORKING"].append("Chess Analysis (Stockfish integration)")
                            log("Analysis completed.")
                            break
                        else:
                            log("Waiting for analysis...")
                            time.sleep(2)
                    else:
                        report["BROKEN"].append(f"Game fetch failed: {r_game.status_code} {r_game.text}")
                        break
                else:
                    report["BROKEN"].append("Chess Analysis timeout")
            else:
                report["BROKEN"].append(f"PGN Import failed: {r.status_code} {r.text}")

            # 5. Learning
            log("Testing Learning (Courses)...")
            r = client.get(f"{BASE_URL}/learning/courses", headers=headers)
            if r.status_code == 200:
                report["WORKING"].append("Learning (Fetch Courses)")
            else:
                report["BROKEN"].append(f"Learning failed: {r.status_code} {r.text}")

            # 6. Coach Dashboard
            log("Testing Coach Dashboard...")
            r = client.get(f"{BASE_URL}/coach/students", headers=headers)
            if r.status_code == 200:
                report["WORKING"].append("Coach Dashboard (Fetch Students)")
            else:
                report["BROKEN"].append(f"Coach Dashboard failed: {r.status_code} {r.text}")

            report["NOT_TESTABLE"].append("Play Chess (WebSocket/Interactive UI not easily testable via simple script, needs browser/ws)")
            report["NOT_TESTABLE"].append("AI Coach (Chat interaction might be WebSocket or external API, need to inspect routes)")

        except Exception as e:
            report["BROKEN"].append(f"Exception during testing: {str(e)}")

    print("\n--- TEST REPORT ---")
    print(report)

if __name__ == "__main__":
    run_tests()

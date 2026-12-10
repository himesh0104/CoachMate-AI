import asyncio
import uuid
from typing import Dict, List, Optional
from fastapi import WebSocket
import chess

class LiveGame:
    def __init__(self, id: str, white_player: str, black_player: str, time_control: int):
        self.id = id
        self.white_player = white_player
        self.black_player = black_player
        self.board = chess.Board()
        self.status = "active"
        self.time_control = time_control
        self.white_time = time_control
        self.black_time = time_control
        
        self.connections: List[WebSocket] = []

    async def broadcast(self, message: dict):
        for connection in self.connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                print(f"Error broadcasting: {e}")

class GameManager:
    def __init__(self):
        self.active_games: Dict[str, LiveGame] = {}
        self.matchmaking_queue: List[dict] = [] # list of {user_id, ws}

    async def find_match(self, user_id: str, websocket: WebSocket):
        # Very simple matchmaking
        for i, queued in enumerate(self.matchmaking_queue):
            if queued["user_id"] != user_id:
                # Found a match
                opponent = self.matchmaking_queue.pop(i)
                game_id = str(uuid.uuid4())
                # Randomly assign colors (simplified here: first is white)
                game = LiveGame(
                    id=game_id, 
                    white_player=user_id, 
                    black_player=opponent["user_id"],
                    time_control=600 # 10 minutes
                )
                game.connections.append(websocket)
                game.connections.append(opponent["websocket"])
                
                self.active_games[game_id] = game
                
                # Notify both players
                await game.broadcast({
                    "type": "game_start",
                    "game_id": game_id,
                    "white": game.white_player,
                    "black": game.black_player,
                    "fen": game.board.fen()
                })
                return game_id
                
        # No match found, add to queue
        self.matchmaking_queue.append({"user_id": user_id, "websocket": websocket})
        return None

    def get_game(self, game_id: str) -> Optional[LiveGame]:
        return self.active_games.get(game_id)

    async def handle_disconnect(self, user_id: str, websocket: WebSocket):
        self.matchmaking_queue = [
            q for q in self.matchmaking_queue
            if q["user_id"] != user_id and q["websocket"] is not websocket
        ]
        for gid, game in list(self.active_games.items()):
            if websocket in game.connections:
                game.connections.remove(websocket)
                if game.status == "active":
                    game.status = "aborted"
                    await game.broadcast({
                        "type": "error",
                        "message": "Opponent disconnected.",
                    })
                if not game.connections:
                    self.active_games.pop(gid, None)

game_manager = GameManager()

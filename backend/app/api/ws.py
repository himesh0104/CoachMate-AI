from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.chess.game_manager import game_manager

router = APIRouter()

@router.websocket("/play/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await websocket.accept()
    
    # Simple auth by passing user_id in path (in production, use tokens)
    game_id = await game_manager.find_match(user_id, websocket)
    
    if not game_id:
        await websocket.send_json({"type": "waiting", "message": "Waiting for opponent..."})
    
    try:
        while True:
            data = await websocket.receive_json()
            
            if data["type"] == "move":
                # Need to find which game this belongs to
                game = None
                for gid, g in game_manager.active_games.items():
                    if user_id in [g.white_player, g.black_player]:
                        game = g
                        break
                        
                if game and game.status == "active":
                    # Attempt move
                    try:
                        move_obj = {"from": data["source"], "to": data["target"]}
                        if "promotion" in data:
                            move_obj["promotion"] = data["promotion"]
                            
                        # Python-chess validates pseudo-legality.
                        # Wait, the frontend is using chess.js SAN, we need to push UCI or SAN to Python chess.
                        # Actually we can just accept UCI: e2e4
                        uci = f"{data['source']}{data['target']}"
                        if "promotion" in data:
                            uci += data["promotion"]
                            
                        move = game.board.push_uci(uci)
                        
                        # Check game end condition
                        if game.board.is_game_over():
                            game.status = "completed"
                            result = game.board.result()
                            await game.broadcast({
                                "type": "game_over",
                                "result": result,
                                "fen": game.board.fen()
                            })
                            # Here we would normally save the game to DB
                        else:
                            await game.broadcast({
                                "type": "move_made",
                                "fen": game.board.fen(),
                                "last_move": uci
                            })
                    except ValueError:
                        # Invalid move
                        await websocket.send_json({"type": "error", "message": "Invalid move"})

    except WebSocketDisconnect:
        await game_manager.handle_disconnect(user_id, websocket)
    except Exception:
        await game_manager.handle_disconnect(user_id, websocket)

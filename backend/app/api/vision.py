import json
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.api.deps import get_current_user
from app.models.user import User
from app.vision.board_scanner import scan_board_image

router = APIRouter()


@router.post("/scan-board")
async def scan_otb_board(
    file: UploadFile = File(...),
    turn: str = Form("w"),
    orientation: str = Form("white"),
    corners_json: Optional[str] = Form(None),
    current_user: User = Depends(get_current_user),
):
    if turn not in ("w", "b"):
        raise HTTPException(status_code=400, detail="turn must be 'w' or 'b'")
    if orientation not in ("white", "black"):
        raise HTTPException(status_code=400, detail="orientation must be 'white' or 'black'")

    manual_corners = None
    if corners_json:
        try:
            manual_corners = json.loads(corners_json)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid corners_json format")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Uploaded image is empty")

    try:
        result = await scan_board_image(
            image_bytes=image_bytes,
            turn=turn,
            orientation=orientation,
            manual_corners=manual_corners,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Vision scan failed: {exc}")

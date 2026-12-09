import base64
import json
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

import chess
import cv2
import httpx
import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)

PIECE_LABELS = [
    "empty",
    "P", "N", "B", "R", "Q", "K",
    "p", "n", "b", "r", "q", "k",
]


def _order_points(pts: np.ndarray) -> np.ndarray:
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]  # top-left
    rect[2] = pts[np.argmax(s)]  # bottom-right
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]  # top-right
    rect[3] = pts[np.argmax(diff)]  # bottom-left
    return rect


def detect_and_warp_board(
    image_bytes: bytes,
    manual_corners: Optional[List[List[float]]] = None,
) -> Tuple[np.ndarray, bool, List[str]]:
    """
    Detect a chessboard quadrilateral via OpenCV adaptive edges/contours and perspective-warp
    it into a normalized 512x512 top-down image.
    """
    warnings: List[str] = []
    arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Unable to decode uploaded image")

    if manual_corners and len(manual_corners) == 4:
        pts = np.array(manual_corners, dtype="float32")
        rect = _order_points(pts)
        warped = cv2.warpPerspective(img, cv2.getPerspectiveTransform(rect, np.array([[0, 0], [511, 0], [511, 511], [0, 511]], dtype="float32")), (512, 512))
        return warped, True, warnings

    # Automatic contour detection
    h, w = img.shape[:2]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 45, 140)
    kernel = np.ones((3, 3), np.uint8)
    dilated = cv2.dilate(edges, kernel, iterations=2)

    contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]

    board_quad = None
    min_area = 0.12 * float(h * w)
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < min_area:
            continue
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        if len(approx) == 4:
            board_quad = approx.reshape(4, 2).astype("float32")
            break

    if board_quad is not None:
        rect = _order_points(board_quad)
        dst = np.array([[0, 0], [511, 0], [511, 511], [0, 511]], dtype="float32")
        matrix = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(img, matrix, (512, 512))
        return warped, True, warnings

    # Fallback: center square crop resized to 512x512
    side = min(h, w)
    y0 = (h - side) // 2
    x0 = (w - side) // 2
    cropped = img[y0 : y0 + side, x0 : x0 + side]
    warped = cv2.resize(cropped, (512, 512), interpolation=cv2.INTER_AREA)
    warnings.append("Automatic outer board contour was weak; center-cropped image. Verify corners/squares below.")
    return warped, False, warnings


def slice_64_squares(warped: np.ndarray) -> List[np.ndarray]:
    """Slice a 512x512 warped board into 64 row-major 64x64 square crops (a8..h1)."""
    squares: List[np.ndarray] = []
    step = 512 // 8
    for r in range(8):
        for c in range(8):
            crop = warped[r * step : (r + 1) * step, c * step : (c + 1) * step]
            squares.append(crop)
    return squares


def _squares_to_fen_placement(grid: List[List[str]]) -> str:
    rows = []
    for r in range(8):
        empty = 0
        row_str = ""
        for c in range(8):
            cell = grid[r][c]
            if not cell or cell == "empty":
                empty += 1
            else:
                if empty > 0:
                    row_str += str(empty)
                    empty = 0
                row_str += cell
        if empty > 0:
            row_str += str(empty)
        rows.append(row_str)
    return "/".join(rows)


def _classify_with_onnx(squares: List[np.ndarray], model_path: str) -> Optional[Tuple[List[List[str]], List[List[float]]]]:
    try:
        import onnxruntime as ort  # type: ignore

        session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
        input_name = session.get_inputs()[0].name
        batch = np.stack([cv2.cvtColor(sq, cv2.COLOR_BGR2RGB).astype("float32") / 255.0 for sq in squares])
        batch = np.transpose(batch, (0, 3, 1, 2))
        logits = session.run(None, {input_name: batch})[0]
        exp = np.exp(logits - np.max(logits, axis=1, keepdims=True))
        probs = exp / np.sum(exp, axis=1, keepdims=True)
        grid: List[List[str]] = []
        conf: List[List[float]] = []
        idx = 0
        for _ in range(8):
            row_p: List[str] = []
            row_c: List[float] = []
            for _ in range(8):
                best_i = int(np.argmax(probs[idx]))
                row_p.append(PIECE_LABELS[best_i])
                row_c.append(round(float(probs[idx][best_i]), 2))
                idx += 1
            grid.append(row_p)
            conf.append(row_c)
        return grid, conf
    except Exception as exc:
        logger.warning(f"ONNX vision inference unavailable: {exc}")
        return None


async def _classify_with_vision_llm(warped_b64: str, turn: str) -> Optional[str]:
    gemini_key = settings.GEMINI_API_KEY or os.environ.get("GEMINI_API_KEY")
    openai_key = settings.OPENAI_API_KEY or os.environ.get("OPENAI_API_KEY")

    prompt = (
        f"Extract the exact chess position FEN from this top-down 8x8 chessboard image (a8 top-left, h1 bottom-right). "
        f"Side to move is '{turn}'. Return JSON only: {{\"fen\": \"<valid FEN>\"}}."
    )

    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            payload = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": prompt},
                            {"inline_data": {"mime_type": "image/jpeg", "data": warped_b64}},
                        ],
                    }
                ],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
            }
            async with httpx.AsyncClient() as client:
                res = await client.post(url, json=payload, timeout=30.0)
                res.raise_for_status()
                text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                fen = json.loads(text[text.find("{") : text.rfind("}") + 1]).get("fen")
                if fen and _is_valid_fen(fen):
                    return fen
        except Exception as exc:
            logger.warning(f"Gemini Vision FEN extraction failed: {exc}")

    if openai_key:
        try:
            headers = {"Authorization": f"Bearer {openai_key}", "Content-Type": "application/json"}
            payload = {
                "model": "gpt-4o-mini",
                "response_format": {"type": "json_object"},
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{warped_b64}"}},
                        ],
                    }
                ],
            }
            async with httpx.AsyncClient() as client:
                res = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload, timeout=30.0)
                res.raise_for_status()
                text = res.json()["choices"][0]["message"]["content"]
                fen = json.loads(text).get("fen")
                if fen and _is_valid_fen(fen):
                    return fen
        except Exception as exc:
            logger.warning(f"OpenAI Vision FEN extraction failed: {exc}")

    return None


def _is_valid_fen(fen: str) -> bool:
    try:
        board = chess.Board(fen)
        return board.king(chess.WHITE) is not None and board.king(chess.BLACK) is not None
    except Exception:
        return False


def _heuristic_occupancy_grid(squares: List[np.ndarray]) -> Tuple[List[List[str]], List[List[float]]]:
    """
    Zero-dependency OpenCV square occupancy & light/dark piece heuristic.
    Detects occupied center patches vs uniform square borders and assigns low confidence
    so the interactive FEN verifier highlights squares for quick human confirmation.
    """
    grid: List[List[str]] = [["empty"] * 8 for _ in range(8)]
    conf: List[List[float]] = [[0.0] * 8 for _ in range(8)]

    for idx, sq in enumerate(squares):
        r, c = divmod(idx, 8)
        gray = cv2.cvtColor(sq, cv2.COLOR_BGR2GRAY)
        center = gray[14:50, 14:50]
        border = np.concatenate([gray[:8, :].ravel(), gray[-8:, :].ravel()])
        center_std = float(np.std(center))
        border_mean = float(np.mean(border))
        center_mean = float(np.mean(center))
        diff = abs(center_mean - border_mean)

        if center_std > 22.0 or diff > 24.0:
            # Occupied heuristic: light vs dark piece
            is_white_piece = center_mean > 135.0
            if r in (0, 7):
                piece = "R" if c in (0, 7) else ("N" if c in (1, 6) else ("B" if c in (2, 5) else ("Q" if c == 3 else "K")))
            else:
                piece = "P"
            grid[r][c] = piece if is_white_piece else piece.lower()
            conf[r][c] = 0.55
        else:
            grid[r][c] = "empty"
            conf[r][c] = 0.85

    # Guarantee valid kings for python-chess verification board
    flat = [cell for row in grid for cell in row]
    if "K" not in flat:
        grid[7][4] = "K"
        conf[7][4] = 0.4
    if "k" not in flat:
        grid[0][4] = "k"
        conf[0][4] = 0.4

    return grid, conf


async def scan_board_image(
    image_bytes: bytes,
    turn: str = "w",
    orientation: str = "white",
    manual_corners: Optional[List[List[float]]] = None,
) -> Dict[str, Any]:
    """Run the 2-stage Hybrid OTB Board Scanner and return warped preview, FEN, and square confidences."""
    warped, contour_found, warnings = detect_and_warp_board(image_bytes, manual_corners)
    if orientation == "black":
        warped = cv2.rotate(warped, cv2.ROTATE_180)

    _, jpg_buf = cv2.imencode(".jpg", warped, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
    warped_b64 = base64.b64encode(jpg_buf.tobytes()).decode("utf-8")

    squares = slice_64_squares(warped)
    method = "opencv_heuristic"
    confidence_grid: List[List[float]] = [[0.9] * 8 for _ in range(8)]

    model_path = getattr(settings, "CHESS_VISION_MODEL_PATH", None)
    if model_path and os.path.exists(model_path):
        onnx_res = _classify_with_onnx(squares, model_path)
        if onnx_res:
            grid, confidence_grid = onnx_res
            placement = _squares_to_fen_placement(grid)
            fen = f"{placement} {turn} - - 0 1"
            method = "onnx_custom"
            if not _is_valid_fen(fen):
                warnings.append("Detected piece placement needs king verification on the editor.")
            return {
                "fen": fen,
                "contour_detected": contour_found,
                "method": method,
                "confidence_grid": confidence_grid,
                "warped_preview_base64": warped_b64,
                "warnings": warnings,
            }

    vision_fen = await _classify_with_vision_llm(warped_b64, turn)
    if vision_fen:
        return {
            "fen": vision_fen,
            "contour_detected": contour_found,
            "method": "multimodal_vision_llm",
            "confidence_grid": confidence_grid,
            "warped_preview_base64": warped_b64,
            "warnings": warnings,
        }

    grid, confidence_grid = _heuristic_occupancy_grid(squares)
    placement = _squares_to_fen_placement(grid)
    fen = f"{placement} {turn} - - 0 1"
    warnings.append(
        "Running in offline heuristic mode (no custom ONNX weights or Vision API key configured). Please confirm piece types on the interactive board before analyzing."
    )
    return {
        "fen": fen,
        "contour_detected": contour_found,
        "method": method,
        "confidence_grid": confidence_grid,
        "warped_preview_base64": warped_b64,
        "warnings": warnings,
    }

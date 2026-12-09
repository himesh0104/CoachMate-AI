import asyncio
import chess
import cv2
import numpy as np

from app.vision.board_scanner import scan_board_image, slice_64_squares


def _synthetic_board_png() -> bytes:
    img = np.full((600, 600, 3), 40, dtype=np.uint8)
    # Draw crisp white-bordered 400x400 chessboard in center
    board = np.zeros((400, 400, 3), dtype=np.uint8)
    step = 50
    for r in range(8):
        for c in range(8):
            color = (230, 230, 220) if (r + c) % 2 == 0 else (110, 140, 90)
            board[r * step : (r + 1) * step, c * step : (c + 1) * step] = color
    # Draw a couple synthetic circular pieces
    cv2.circle(board, (225, 25), 14, (20, 20, 20), -1)
    cv2.circle(board, (225, 375), 14, (250, 250, 250), -1)
    img[100:500, 100:500] = board
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


def test_slice_and_scan_synthetic_board():
    png_bytes = _synthetic_board_png()
    result = asyncio.run(scan_board_image(png_bytes, turn="w", orientation="white"))
    assert "fen" in result
    assert len(result["confidence_grid"]) == 8
    assert len(result["confidence_grid"][0]) == 8
    assert len(result["warped_preview_base64"]) > 100
    # Valid chess.Board construction
    b = chess.Board(result["fen"])
    assert b.king(chess.WHITE) is not None
    assert b.king(chess.BLACK) is not None

    warped = np.zeros((512, 512, 3), dtype=np.uint8)
    squares = slice_64_squares(warped)
    assert len(squares) == 64
    assert squares[0].shape == (64, 64, 3)

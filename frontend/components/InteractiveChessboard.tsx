'use client';

import { useMemo, useState } from 'react';
import { Chessboard } from 'react-chessboard';
import { Chess, Square } from 'chess.js';

export interface BoardArrow {
  from: string;
  to: string;
  color?: string;
}

interface InteractiveChessboardProps {
  initialFen?: string;
  readonly?: boolean;
  onMove?: (sourceSquare: string, targetSquare: string, piece: string) => boolean | Promise<boolean>;
  onSquareSelect?: (square: string) => void;
  orientation?: 'white' | 'black';
  arrows?: BoardArrow[];
  highlights?: string[];
  resetKey?: number;
}

export default function InteractiveChessboard({
  initialFen = 'start',
  readonly = false,
  onMove,
  onSquareSelect,
  orientation = 'white',
  arrows = [],
  highlights = [],
  resetKey = 0,
}: InteractiveChessboardProps) {
  const [moveOverride, setMoveOverride] = useState<{ baseFen: string; resetKey: number; fen: string } | null>(null);
  const [selectedState, setSelectedState] = useState<{ fen: string; square: string } | null>(null);
  const selectedSquare = selectedState?.fen === initialFen ? selectedState.square : null;

  const activeFen =
    moveOverride?.baseFen === initialFen && moveOverride?.resetKey === resetKey
      ? moveOverride.fen
      : initialFen;
  const game = useMemo(() => {
    try {
      return activeFen === 'start' || activeFen === '' ? new Chess() : new Chess(activeFen);
    } catch {
      return new Chess();
    }
  }, [activeFen]);

  const v5Arrows = useMemo(
    () =>
      arrows
        .filter((a) => a.from && a.to)
        .map((a) => ({
          startSquare: a.from,
          endSquare: a.to,
          color: a.color || 'rgba(245, 158, 11, 0.85)',
        })),
    [arrows]
  );

  const squareStyles = useMemo(() => {
    const styles: Record<string, React.CSSProperties> = {};
    for (const sq of highlights) {
      styles[sq] = {
        backgroundColor: 'rgba(245, 158, 11, 0.38)',
        boxShadow: 'inset 0 0 0 2px rgba(245, 158, 11, 0.85)',
      };
    }
    if (selectedSquare) {
      styles[selectedSquare] = {
        backgroundColor: 'rgba(99, 102, 241, 0.4)',
        boxShadow: 'inset 0 0 0 2px rgba(99, 102, 241, 0.9)',
      };
    }
    return styles;
  }, [highlights, selectedSquare]);

  function attemptMove(sourceSquare: string, targetSquare: string): boolean {
    if (readonly) return false;
    try {
      const pieceObj = game.get(sourceSquare as Square);
      const pieceStr = pieceObj ? `${pieceObj.color}${pieceObj.type.toUpperCase()}` : '';

      const probe = new Chess(game.fen());
      const move = probe.move({
        from: sourceSquare,
        to: targetSquare,
        promotion: 'q',
      });
      if (move === null) return false;

      if (onMove) {
        const result = onMove(sourceSquare, targetSquare, pieceStr);
        if (result === false) return false;
      }

      setMoveOverride({ baseFen: initialFen, resetKey, fen: probe.fen() });
      setSelectedState(null);
      return true;
    } catch {
      return false;
    }
  }

  return (
    <div className="w-full max-w-2xl mx-auto">
      <Chessboard
        options={{
          position: game.fen(),
          allowDragging: !readonly,
          boardOrientation: orientation,
          arrows: v5Arrows,
          squareStyles,
          darkSquareStyle: { backgroundColor: '#6f8f54' },
          lightSquareStyle: { backgroundColor: '#ebecd0' },
          animationDurationInMs: 180,
          onPieceDrop: ({ sourceSquare, targetSquare }) => {
            if (!targetSquare) return false;
            return attemptMove(sourceSquare, targetSquare);
          },
          onSquareClick: ({ square }) => {
            if (onSquareSelect) {
              onSquareSelect(square);
              return;
            }
            if (readonly) return;
            if (!selectedSquare) {
              const p = game.get(square as Square);
              if (p && p.color === game.turn()) {
                setSelectedState({ fen: initialFen, square });
              }
            } else if (selectedSquare === square) {
              setSelectedState(null);
            } else {
              const moved = attemptMove(selectedSquare, square);
              if (!moved) {
                const p = game.get(square as Square);
                setSelectedState(p && p.color === game.turn() ? { fen: initialFen, square } : null);
              }
            }
          },
        }}
      />
    </div>
  );
}

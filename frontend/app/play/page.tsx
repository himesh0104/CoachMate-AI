'use client';

import { useState, useRef } from 'react';
import InteractiveChessboard from '@/components/InteractiveChessboard';

export default function PlayPage() {
  const [fen, setFen] = useState('start');
  const [status, setStatus] = useState('connect');
  const [result, setResult] = useState<string | null>(null);
  const [color, setColor] = useState<'white' | 'black'>('white');
  const [error, setError] = useState('');
  const wsRef = useRef<WebSocket | null>(null);

  const connect = async () => {
    setError('');
    try {
      const tokenRes = await fetch('/api/backend/api/auth/ws-token');
      if (!tokenRes.ok) {
        throw new Error('Please log in to play.');
      }
      const { user_id } = await tokenRes.json();
      const wsBase = (process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000').replace(/^http/, 'ws');
      const ws = new WebSocket(`${wsBase}/ws/play/${user_id}`);

      ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === 'waiting') {
          setStatus('waiting');
        } else if (data.type === 'game_start') {
          setStatus('playing');
          setColor(data.white === user_id ? 'white' : 'black');
          setFen(data.fen);
        } else if (data.type === 'move_made') {
          setFen(data.fen);
        } else if (data.type === 'game_over') {
          setStatus('game_over');
          setFen(data.fen);
          setResult(data.result);
        } else if (data.type === 'error') {
          setError(data.message);
        }
      };

      wsRef.current = ws;
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to connect to matchmaking');
    }
  };

  const handleMove = (sourceSquare: string, targetSquare: string, piece: string) => {
    if (status !== 'playing' || !wsRef.current) return false;
    const isPromo = piece.toUpperCase().endsWith('P') && (targetSquare[1] === '1' || targetSquare[1] === '8');

    wsRef.current.send(
      JSON.stringify({
        type: 'move',
        source: sourceSquare,
        target: targetSquare,
        promotion: isPromo ? 'q' : undefined,
      })
    );
    return true;
  };

  return (
    <div className="py-8 px-8 max-w-5xl mx-auto space-y-8">
      <div className="flex justify-between items-center bg-card p-6 rounded-2xl shadow-sm border">
        <h1 className="text-2xl font-bold">Live Chess Matchmaking</h1>
      </div>

      <div className="bg-card p-8 rounded-2xl shadow-sm border flex flex-col items-center space-y-6">
        {error && <div className="text-sm text-destructive">{error}</div>}

        {status === 'connect' && (
          <div className="text-center py-12">
            <h2 className="text-xl font-medium mb-6">Ready for a live match?</h2>
            <button
              onClick={connect}
              className="px-8 py-4 bg-primary text-primary-foreground font-bold rounded-xl shadow hover:bg-primary/90 transition-colors"
            >
              Find Match
            </button>
          </div>
        )}

        {status === 'waiting' && (
          <div className="text-center py-12">
            <p className="text-lg font-medium animate-pulse">Waiting for an opponent...</p>
          </div>
        )}

        {(status === 'playing' || status === 'game_over') && (
          <div className="w-full max-w-xl space-y-4">
            {result && (
              <div className="p-3 rounded-xl bg-muted text-center font-semibold">
                Game Over — Result: {result}
              </div>
            )}
            <InteractiveChessboard
              initialFen={fen}
              orientation={color}
              onMove={handleMove}
              readonly={status === 'game_over'}
            />
          </div>
        )}
      </div>
    </div>
  );
}

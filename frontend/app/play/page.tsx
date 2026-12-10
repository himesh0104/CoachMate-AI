'use client';

import { useState, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { Chess } from 'chess.js';
import { Bot, Loader2, RotateCcw, Sparkles, Swords, Users } from 'lucide-react';
import InteractiveChessboard from '@/components/InteractiveChessboard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

export default function PlayPage() {
  const router = useRouter();
  const [mode, setMode] = useState<'ai' | 'pvp'>('ai');

  // Solo vs Stockfish AI state
  const [aiGame, setAiGame] = useState(() => new Chess());
  const [aiSkill, setAiSkill] = useState(8);
  const [aiThinking, setAiThinking] = useState(false);
  const [analyzingGame, setAnalyzingGame] = useState(false);

  // Live PvP Matchmaking state
  const [fen, setFen] = useState('start');
  const [status, setStatus] = useState<'connect' | 'waiting' | 'playing' | 'game_over'>('connect');
  const [result, setResult] = useState<string | null>(null);
  const [color, setColor] = useState<'white' | 'black'>('white');
  const [error, setError] = useState('');
  const wsRef = useRef<WebSocket | null>(null);

  const handleAiMove = (sourceSquare: string, targetSquare: string, piece: string) => {
    if (aiThinking || aiGame.isGameOver()) return false;
    const isPromo = piece.toUpperCase().endsWith('P') && (targetSquare[1] === '1' || targetSquare[1] === '8');

    const next = new Chess();
    next.loadPgn(aiGame.pgn());
    const move = next.move({
      from: sourceSquare,
      to: targetSquare,
      promotion: isPromo ? 'q' : undefined,
    });
    if (!move) return false;

    setAiGame(next);
    setError('');

    if (next.isGameOver()) return true;

    setAiThinking(true);
    fetch('/api/backend/api/chess/play-ai-move', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fen: next.fen(), skill_level: aiSkill }),
    })
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Engine move failed');
        if (data.best_move) {
          const reply = new Chess();
          reply.loadPgn(next.pgn());
          reply.move({
            from: data.best_move.slice(0, 2),
            to: data.best_move.slice(2, 4),
            promotion: data.best_move.slice(4) || 'q',
          });
          setAiGame(reply);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : 'Stockfish unavailable'))
      .finally(() => setAiThinking(false));

    return true;
  };

  const resetAiGame = () => {
    setAiGame(new Chess());
    setError('');
  };

  const analyzeAiGame = async () => {
    const pgn = aiGame.pgn();
    if (!pgn.trim()) return;
    setAnalyzingGame(true);
    setError('');
    try {
      const res = await fetch('/api/chess/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pgn, source: 'play_ai' }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to import game');
      router.push(`/analyze/${data.gameId}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Could not analyze game');
      setAnalyzingGame(false);
    }
  };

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
      ws.onerror = () => {
        setError('Unable to connect to live matchmaking server.');
      };

      wsRef.current = ws;
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Unable to connect to matchmaking');
    }
  };

  const handlePvpMove = (sourceSquare: string, targetSquare: string, piece: string) => {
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

  const aiGameOverText = aiGame.isCheckmate()
    ? `Checkmate — ${aiGame.turn() === 'w' ? 'Stockfish' : 'You'} won!`
    : aiGame.isDraw()
    ? 'Game drawn!'
    : null;

  return (
    <div className="py-8 px-4 sm:px-8 max-w-6xl mx-auto space-y-6">
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 bg-card p-6 rounded-2xl shadow-sm border">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Swords className="w-6 h-6 text-primary" />
            Play Chess
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Spar against Stockfish AI and import your game for full MultiPV coaching, or match live.
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant={mode === 'ai' ? 'default' : 'outline'} size="sm" onClick={() => setMode('ai')}>
            <Bot className="w-4 h-4 mr-1.5" />
            Play vs Stockfish
          </Button>
          <Button variant={mode === 'pvp' ? 'default' : 'outline'} size="sm" onClick={() => setMode('pvp')}>
            <Users className="w-4 h-4 mr-1.5" />
            Live Matchmaking
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-destructive/10 border border-destructive/30 text-destructive text-sm font-medium">
          {error}
        </div>
      )}

      {mode === 'ai' ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="lg:col-span-2 p-6 flex flex-col items-center justify-center">
            <div className="w-full max-w-[520px]">
              <InteractiveChessboard
                initialFen={aiGame.fen()}
                orientation="white"
                onMove={handleAiMove}
                readonly={aiThinking || aiGame.isGameOver()}
              />
            </div>
          </Card>

          <Card className="flex flex-col justify-between">
            <CardHeader>
              <CardTitle className="text-lg">Stockfish Sparring</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4 text-sm">
              <div className="space-y-2">
                <label className="text-xs font-semibold uppercase text-muted-foreground">
                  Engine Strength (Depth {Math.max(2, Math.floor(2 + aiSkill / 2))})
                </label>
                <input
                  type="range"
                  min={2}
                  max={20}
                  step={2}
                  value={aiSkill}
                  onChange={(e) => setAiSkill(Number(e.target.value))}
                  className="w-full"
                />
              </div>

              <div className="p-3 rounded-lg bg-muted/50 border text-xs">
                {aiThinking ? (
                  <span className="flex items-center gap-2 text-primary font-medium">
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                    Stockfish is calculating...
                  </span>
                ) : aiGameOverText ? (
                  <span className="font-semibold text-emerald-600 dark:text-emerald-400">{aiGameOverText}</span>
                ) : (
                  <span>Your move as White. Drag a piece to play.</span>
                )}
              </div>

              <div className="max-h-48 overflow-y-auto p-3 rounded-lg bg-muted/30 border font-mono text-xs">
                {aiGame.history().length === 0 ? 'No moves played yet.' : aiGame.pgn()}
              </div>
            </CardContent>
            <div className="p-6 pt-0 space-y-2">
              <Button
                className="w-full"
                onClick={analyzeAiGame}
                disabled={aiGame.history().length === 0 || analyzingGame}
              >
                {analyzingGame ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Sparkles className="w-4 h-4 mr-2" />}
                Analyze This Game
              </Button>
              <Button variant="outline" className="w-full" onClick={resetAiGame}>
                <RotateCcw className="w-4 h-4 mr-2" />
                New Game
              </Button>
            </div>
          </Card>
        </div>
      ) : (
        <div className="bg-card p-8 rounded-2xl shadow-sm border flex flex-col items-center space-y-6">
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
                onMove={handlePvpMove}
                readonly={status === 'game_over'}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

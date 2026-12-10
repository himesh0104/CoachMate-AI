'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import { Chess } from 'chess.js';
import {
  Bot,
  ChevronLeft,
  ChevronRight,
  Clock,
  FastForward,
  Loader2,
  Rewind,
  Sparkles,
  Swords,
} from 'lucide-react';
import InteractiveChessboard, { BoardArrow } from '@/components/InteractiveChessboard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';

interface MoveMistake {
  id: string;
  type: string;
  loss: number;
  win_prob_loss?: number;
  best_move: string;
  best_move_san?: string;
  classification?: string;
  sub_classification?: string;
  tactical_motifs: string[];
  positional_flags: string[];
  board_annotations?: { arrows?: BoardArrow[]; highlights?: string[] };
}

interface AnalyzedMove {
  id: string;
  ply: number;
  move_number: number;
  color: string;
  san: string;
  uci: string;
  fen_before: string;
  fen_after: string;
  clock_time?: number | null;
  is_time_pressure?: boolean;
  phase?: string;
  evaluation?: number | null;
  win_prob_after?: number | null;
  win_prob_loss?: number | null;
  quality?: string | null;
  mistake?: MoveMistake | null;
}

interface GamePayload {
  id: string;
  white_player?: string;
  black_player?: string;
  result?: string;
  opening?: string;
  pgn: string;
  moves: AnalyzedMove[];
  analysis?: {
    status: string;
    progress: number;
    white_accuracy: number;
    black_accuracy: number;
    white_acpl: number;
    black_acpl: number;
    white_blunders: number;
    black_blunders: number;
  } | null;
}

const QUALITY_BADGE: Record<string, string> = {
  blunder: 'bg-red-500/15 text-red-600 dark:text-red-400 border-red-500/30',
  mistake: 'bg-orange-500/15 text-orange-600 dark:text-orange-400 border-orange-500/30',
  inaccuracy: 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border-amber-500/30',
  best: 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border-emerald-500/30',
  great: 'bg-sky-500/15 text-sky-600 dark:text-sky-400 border-sky-500/30',
  good: 'bg-muted text-muted-foreground border-border',
};

export default function AnalysisWorkspace({ gameId, initialPgn }: { gameId: string; initialPgn: string }) {
  const [gameData, setGameData] = useState<GamePayload | null>(null);
  const [currentPly, setCurrentPly] = useState(0);

  const fallbackMoves = useMemo(() => {
    const c = new Chess();
    try {
      c.loadPgn(initialPgn);
      return c.history({ verbose: true }).map((m) => m.after);
    } catch {
      return [];
    }
  }, [initialPgn]);

  const fetchGame = useCallback(async () => {
    try {
      const res = await fetch(`/api/backend/api/chess/${gameId}`, { cache: 'no-store' });
      if (res.ok) {
        const data: GamePayload = await res.json();
        return data;
      }
    } catch (e) {
      console.error(e);
    }
    return null;
  }, [gameId]);

  useEffect(() => {
    let cancelled = false;
    let es: EventSource | null = null;
    let pollTimer: NodeJS.Timeout | null = null;

    void (async () => {
      const data = await fetchGame();
      if (cancelled) return;
      if (data) setGameData(data);
      const status = data?.analysis?.status;
      if (status === 'completed' || status === 'failed') return;

      try {
        es = new EventSource(`/api/backend/api/chess/${gameId}/stream`);
        es.onmessage = (ev) => {
          const msg = JSON.parse(ev.data);
          setGameData((prev) =>
            prev && prev.analysis
              ? { ...prev, analysis: { ...prev.analysis, status: msg.status, progress: msg.progress } }
              : prev
          );
          if (msg.status === 'completed' || msg.status === 'failed') {
            void fetchGame().then((fresh) => {
              if (!cancelled && fresh) setGameData(fresh);
            });
            es?.close();
          }
        };
        es.onerror = () => {
          es?.close();
        };
      } catch {
        // Fallback polling
      }

      pollTimer = setInterval(async () => {
        const updated = await fetchGame();
        if (!cancelled && updated) {
          setGameData(updated);
          if (updated.analysis?.status === 'completed' || updated.analysis?.status === 'failed') {
            if (pollTimer) clearInterval(pollTimer);
          }
        }
      }, 2500);
    })();

    return () => {
      cancelled = true;
      es?.close();
      if (pollTimer) clearInterval(pollTimer);
    };
  }, [fetchGame, gameId]);

  const moves = useMemo(() => gameData?.moves || [], [gameData]);
  const totalPlies = moves.length > 0 ? moves.length : fallbackMoves.length;
  const activeMove = currentPly > 0 && moves[currentPly - 1] ? moves[currentPly - 1] : null;

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === 'ArrowLeft') setCurrentPly((p) => Math.max(0, p - 1));
      else if (e.key === 'ArrowRight') setCurrentPly((p) => Math.min(totalPlies, p + 1));
      else if (e.key === 'Home') setCurrentPly(0);
      else if (e.key === 'End') setCurrentPly(totalPlies);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [totalPlies]);

  const displayFen = useMemo(() => {
    if (currentPly === 0) return 'start';
    if (activeMove) return activeMove.fen_after;
    return fallbackMoves[currentPly - 1] || 'start';
  }, [activeMove, currentPly, fallbackMoves]);

  const arrows = activeMove?.mistake?.board_annotations?.arrows || [];
  const highlights = activeMove?.mistake?.board_annotations?.highlights || [];

  const status = gameData?.analysis?.status || 'processing';
  const progress = gameData?.analysis?.progress ?? 0;

  return (
    <div className="flex h-full flex-col lg:flex-row gap-4 p-4 lg:p-6 overflow-hidden">
      {/* Left: Chessboard + Controls + Eval Graph */}
      <div className="flex-1 flex flex-col gap-4 max-w-2xl min-h-0">
        <Card className="flex-1 flex flex-col items-center justify-center bg-card/60 p-4 min-h-0">
          <div className="w-full max-w-[500px]">
            <InteractiveChessboard
              initialFen={displayFen}
              readonly={true}
              arrows={arrows}
              highlights={highlights}
            />
          </div>
        </Card>

        {/* Playback Controls */}
        <Card className="p-3 flex items-center justify-between gap-2 shrink-0">
          <div className="text-xs text-muted-foreground">
            {gameData?.white_player || 'White'} vs {gameData?.black_player || 'Black'}
            {gameData?.opening ? ` • ${gameData.opening}` : ''}
          </div>
          <div className="flex items-center gap-1.5">
            <Button variant="outline" size="icon" onClick={() => setCurrentPly(0)} disabled={currentPly === 0}>
              <Rewind className="w-4 h-4" />
            </Button>
            <Button variant="outline" size="icon" onClick={() => setCurrentPly((p) => Math.max(0, p - 1))} disabled={currentPly === 0}>
              <ChevronLeft className="w-4 h-4" />
            </Button>
            <span className="font-mono text-xs px-2">
              {currentPly}/{totalPlies}
            </span>
            <Button variant="outline" size="icon" onClick={() => setCurrentPly((p) => Math.min(totalPlies, p + 1))} disabled={currentPly >= totalPlies}>
              <ChevronRight className="w-4 h-4" />
            </Button>
            <Button variant="outline" size="icon" onClick={() => setCurrentPly(totalPlies)} disabled={currentPly >= totalPlies}>
              <FastForward className="w-4 h-4" />
            </Button>
          </div>
        </Card>

        {/* Interactive Evaluation Graph */}
        {moves.length > 0 && (
          <Card className="p-3 shrink-0">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground mb-1.5">
              Evaluation Timeline (Click any ply)
            </div>
            <svg viewBox={`0 0 ${Math.max(100, moves.length * 10)} 60`} className="w-full h-16 bg-muted/30 rounded">
              <line x1="0" y1="30" x2={Math.max(100, moves.length * 10)} y2="30" stroke="currentColor" strokeOpacity="0.2" />
              <polyline
                fill="none"
                stroke="#6366f1"
                strokeWidth="2"
                points={moves
                  .map((m, idx) => {
                    const ev = Math.max(-5, Math.min(5, m.evaluation ?? 0));
                    const y = 30 - ev * 5;
                    return `${idx * 10 + 5},${y}`;
                  })
                  .join(' ')}
              />
              {moves.map((m, idx) => {
                const ev = Math.max(-5, Math.min(5, m.evaluation ?? 0));
                const y = 30 - ev * 5;
                const isMistake = m.quality === 'blunder' || m.quality === 'mistake';
                return (
                  <circle
                    key={m.id}
                    cx={idx * 10 + 5}
                    cy={y}
                    r={currentPly === m.ply ? 4 : isMistake ? 3 : 1.5}
                    fill={currentPly === m.ply ? '#f59e0b' : isMistake ? '#ef4444' : '#6366f1'}
                    className="cursor-pointer"
                    onClick={() => setCurrentPly(m.ply)}
                  />
                );
              })}
            </svg>
          </Card>
        )}
      </div>

      {/* Right: Live Status, Move Details, Socratic & Shadow Replay Triggers */}
      <div className="flex-1 flex flex-col gap-4 min-h-0">
        {status !== 'completed' && status !== 'failed' && (
          <Card className="p-4 border-indigo-500/30 bg-indigo-500/5 shrink-0">
            <div className="flex items-center justify-between text-sm font-medium mb-2">
              <span className="flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin text-indigo-500" />
                Stockfish MultiPV &amp; Motif Analysis ({status})
              </span>
              <span className="font-mono">{progress}%</span>
            </div>
            <Progress value={progress} className="h-2" />
          </Card>
        )}

        {status === 'failed' && (
          <Card className="p-4 border-destructive/30 bg-destructive/10 shrink-0 text-sm text-destructive font-medium">
            Stockfish analysis failed for this game. Verify the PGN contains valid legal moves.
          </Card>
        )}

        {gameData?.analysis?.status === 'completed' && (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 shrink-0">
            <Card className="p-3">
              <div className="text-[11px] text-muted-foreground">White Accuracy</div>
              <div className="text-xl font-bold">{gameData.analysis.white_accuracy}%</div>
            </Card>
            <Card className="p-3">
              <div className="text-[11px] text-muted-foreground">Black Accuracy</div>
              <div className="text-xl font-bold">{gameData.analysis.black_accuracy}%</div>
            </Card>
            <Card className="p-3">
              <div className="text-[11px] text-muted-foreground">White ACPL</div>
              <div className="text-xl font-bold">{gameData.analysis.white_acpl}</div>
            </Card>
            <Card className="p-3">
              <div className="text-[11px] text-muted-foreground">Total Blunders</div>
              <div className="text-xl font-bold text-red-500">
                {gameData.analysis.white_blunders + gameData.analysis.black_blunders}
              </div>
            </Card>
          </div>
        )}

        {/* Active Move Coach Card */}
        <Card className="shrink-0 border shadow-sm">
          <CardHeader className="py-3 border-b bg-muted/20">
            <CardTitle className="text-sm flex items-center justify-between">
              <span className="flex items-center gap-2">
                <Bot className="w-4 h-4 text-indigo-500" />
                {activeMove ? `Move ${activeMove.move_number}${activeMove.color === 'w' ? '.' : '...'} ${activeMove.san}` : 'Starting Position'}
              </span>
              {activeMove?.quality && (
                <span className={`px-2 py-0.5 rounded-full text-xs border capitalize ${QUALITY_BADGE[activeMove.quality] || QUALITY_BADGE.good}`}>
                  {activeMove.quality}
                </span>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent className="p-4 space-y-3 text-sm">
            {!activeMove ? (
              <p className="text-muted-foreground">
                Step through moves or click any red dot on the evaluation timeline to inspect tactical motifs and launch Socratic coaching.
              </p>
            ) : activeMove.mistake ? (
              <>
                <div className="flex flex-wrap gap-1.5">
                  {activeMove.phase && (
                    <span className="px-2 py-0.5 rounded bg-muted text-xs capitalize">{activeMove.phase}</span>
                  )}
                  {activeMove.is_time_pressure && (
                    <span className="px-2 py-0.5 rounded bg-red-500/15 text-red-500 text-xs inline-flex items-center gap-1">
                      <Clock className="w-3 h-3" /> Time Trouble
                    </span>
                  )}
                  {activeMove.mistake.tactical_motifs.map((m) => (
                    <span key={m} className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-600 dark:text-amber-400 text-xs capitalize">
                      {m.replace(/_/g, ' ')}
                    </span>
                  ))}
                </div>
                <p className="text-muted-foreground">
                  Played <strong>{activeMove.san}</strong> (costing{' '}
                  <strong>{activeMove.mistake.win_prob_loss ?? activeMove.win_prob_loss ?? 0}%</strong> winning chances). Engine prefers{' '}
                  <strong>{activeMove.mistake.best_move_san || activeMove.mistake.best_move}</strong>.
                </p>
                <div className="flex flex-wrap gap-2 pt-1">
                  <Link
                    href={`/coach-ai?gameId=${gameId}&ply=${activeMove.ply}`}
                    className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-primary text-primary-foreground text-xs font-semibold hover:bg-primary/90"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    Coach Me Here (Socratic)
                  </Link>
                  <Link
                    href={`/puzzles?mode=shadow&gameId=${gameId}&ply=${activeMove.ply}`}
                    className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700"
                  >
                    <Swords className="w-3.5 h-3.5" />
                    Shadow Replay
                  </Link>
                </div>
              </>
            ) : (
              <p className="text-muted-foreground">
                Solid move ({activeMove.quality || 'good'}) • Eval: {activeMove.evaluation ?? 0} • Phase: {activeMove.phase || 'middlegame'}.
              </p>
            )}
          </CardContent>
        </Card>

        {/* Move List */}
        <Card className="flex-1 flex flex-col min-h-0">
          <CardHeader className="py-3 border-b">
            <CardTitle className="text-sm">Move Breakdown</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 overflow-y-auto p-3">
            <div className="grid grid-cols-2 gap-1.5">
              {moves.map((m) => (
                <button
                  key={m.id}
                  onClick={() => setCurrentPly(m.ply)}
                  className={`flex items-center justify-between px-3 py-2 rounded-lg text-xs border text-left transition-colors ${
                    currentPly === m.ply
                      ? 'border-primary bg-primary/10 font-semibold'
                      : 'border-transparent hover:bg-muted'
                  }`}
                >
                  <span>
                    {m.move_number}
                    {m.color === 'w' ? '.' : '...'} {m.san}
                  </span>
                  <span className="flex items-center gap-1.5">
                    {m.clock_time !== null && m.clock_time !== undefined && (
                      <span className="text-[10px] text-muted-foreground font-mono">{m.clock_time}s</span>
                    )}
                    {m.quality && m.quality !== 'good' && (
                      <span className={`px-1.5 py-0.5 rounded text-[10px] border capitalize ${QUALITY_BADGE[m.quality] || ''}`}>
                        {m.quality}
                      </span>
                    )}
                  </span>
                </button>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

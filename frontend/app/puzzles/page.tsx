'use client';

import { Suspense, useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'next/navigation';
import { Chess } from 'chess.js';
import { motion, AnimatePresence } from 'framer-motion';
import { Bot, CheckCircle2, Loader2, Swords, Target, XCircle, Zap } from 'lucide-react';
import InteractiveChessboard from '@/components/InteractiveChessboard';
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';

interface PuzzleData {
  id: string;
  fen: string;
  moves: string[];
  accepted_moves?: string[];
  rating: number;
  themes: string;
  is_user_mistake?: boolean;
  axis_tag?: string;
  is_review?: boolean;
}

interface ShadowState {
  fen: string;
  orientation: 'white' | 'black';
  played_san?: string;
  best_move_san?: string;
  motifs: string[];
  plies_completed: number;
  max_plies: number;
  completed: boolean;
  feedback: string;
}

function PuzzlesInner() {
  const searchParams = useSearchParams();
  const initialMode = searchParams.get('mode') === 'shadow' ? 'shadow' : 'curriculum';
  const mistakeIdParam = searchParams.get('mistakeId');
  const gameIdParam = searchParams.get('gameId');
  const plyParam = searchParams.get('ply');

  const [mode, setMode] = useState<'curriculum' | 'shadow'>(initialMode);
  const [puzzle, setPuzzle] = useState<PuzzleData | null>(null);
  const [loading, setLoading] = useState(true);
  const [game, setGame] = useState(new Chess());
  const [solved, setSolved] = useState<boolean | null>(null);
  const [moveIndex, setMoveIndex] = useState(0);
  const [playerRating, setPlayerRating] = useState(1200);
  const [weakestAxis, setWeakestAxis] = useState('tactical_vision');

  const [shadow, setShadow] = useState<ShadowState | null>(null);
  const [shadowLoading, setShadowLoading] = useState(false);
  const [boardResetKey, setBoardResetKey] = useState(0);
  const [error, setError] = useState('');
  const [revealedLine, setRevealedLine] = useState('');

  const loadCurriculum = useCallback(async () => {
    setLoading(true);
    setSolved(null);
    setMoveIndex(0);
    setRevealedLine('');
    setError('');
    try {
      const res = await fetch('/api/backend/api/puzzles/curriculum', { cache: 'no-store' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Could not load puzzle curriculum');
      }
      const data = await res.json();
      const p: PuzzleData = data.next_puzzle;
      setPuzzle(p);
      setPlayerRating(data.stats?.puzzle_rating ?? 1200);
      setWeakestAxis(data.stats?.weakest_axis ?? 'tactical_vision');
      if (p?.fen) {
        setGame(new Chess(p.fen));
        setBoardResetKey((k) => k + 1);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load puzzles');
    } finally {
      setLoading(false);
    }
  }, []);

  const startShadowReplay = useCallback(async () => {
    setShadowLoading(true);
    setError('');
    try {
      const res = await fetch('/api/backend/api/puzzles/shadow-replay/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          mistake_id: mistakeIdParam || undefined,
          game_id: gameIdParam || undefined,
          ply: plyParam ? Number(plyParam) : undefined,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Could not start Shadow Replay');
      }
      const data = await res.json();
      setShadow({
        fen: data.fen,
        orientation: data.orientation || 'white',
        played_san: data.played_san,
        best_move_san: data.best_move_san,
        motifs: data.motifs || [],
        plies_completed: 0,
        max_plies: data.max_plies || 3,
        completed: false,
        feedback: data.played_san
          ? `In your game you played ${data.played_san}. Replay this critical moment cleanly against Stockfish!`
          : 'Play the strongest continuation for 3 moves against Stockfish.',
      });
      setBoardResetKey((k) => k + 1);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to start Shadow Replay');
    } finally {
      setShadowLoading(false);
    }
  }, [gameIdParam, mistakeIdParam, plyParam]);

  useEffect(() => {
    const timer = setTimeout(() => {
      if (mode === 'curriculum') {
        void loadCurriculum();
      } else {
        void startShadowReplay();
      }
    }, 0);
    return () => clearTimeout(timer);
  }, [mode, loadCurriculum, startShadowReplay]);

  const submitAttempt = async (success: boolean) => {
    if (!puzzle) return;
    try {
      const res = await fetch(`/api/backend/api/puzzles/${puzzle.id}/attempt?success=${success}`, {
        method: 'POST',
      });
      if (res.ok) {
        const data = await res.json();
        if (data.new_rating) setPlayerRating(data.new_rating);
      }
    } catch (e) {
      console.error(e);
    }
  };

  const handleCurriculumMove = (source: string, target: string, piece: string) => {
    if (solved !== null || !puzzle) return false;
    const isPromo = piece.toUpperCase().endsWith('P') && (target[1] === '8' || target[1] === '1');
    const uci = `${source}${target}${isPromo ? 'q' : ''}`;

    const copy = new Chess(game.fen());
    const legal = copy.move({ from: source, to: target, promotion: 'q' });
    if (!legal) return false;

    fetch(`/api/backend/api/puzzles/${puzzle.id}/validate-move`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ uci, move_index: moveIndex }),
    })
      .then(async (r) => {
        const res = await r.json();
        if (!r.ok) throw new Error(res.detail || 'Move validation failed');
        return res;
      })
      .then((res) => {
        if (res.correct) {
          setGame(copy);
          if (res.completed) {
            setSolved(true);
            submitAttempt(true);
          } else if (res.opponent_reply) {
            setTimeout(() => {
              const next = new Chess(copy.fen());
              next.move({
                from: res.opponent_reply.slice(0, 2),
                to: res.opponent_reply.slice(2, 4),
                promotion: res.opponent_reply.slice(4) || 'q',
              });
              setGame(next);
              setMoveIndex((idx) => idx + 2);
            }, 350);
          }
        } else {
          setSolved(false);
          submitAttempt(false);
          setGame(new Chess(game.fen()));
          setBoardResetKey((k) => k + 1);
        }
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Move validation error');
        setBoardResetKey((k) => k + 1);
      });

    return true;
  };

  const handleShadowMove = (source: string, target: string, piece: string) => {
    if (!shadow || shadow.completed || shadowLoading) return false;
    const isPromo = piece.toUpperCase().endsWith('P') && (target[1] === '8' || target[1] === '1');
    const uci = `${source}${target}${isPromo ? 'q' : ''}`;

    setShadowLoading(true);
    setError('');
    fetch('/api/backend/api/puzzles/shadow-replay/step', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        fen: shadow.fen,
        user_uci: uci,
        plies_completed: shadow.plies_completed,
        max_plies: shadow.max_plies,
      }),
    })
      .then(async (r) => {
        const res = await r.json();
        if (!r.ok) throw new Error(res.detail || 'Shadow Replay move failed');
        return res;
      })
      .then((res) => {
        setShadow((prev) =>
          prev
            ? {
                ...prev,
                fen: res.fen,
                plies_completed: res.plies_completed,
                completed: res.completed,
                feedback: res.feedback,
              }
            : prev
        );
        if (!res.accepted) {
          setBoardResetKey((k) => k + 1);
        }
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Shadow Replay move failed');
        setBoardResetKey((k) => k + 1);
      })
      .finally(() => setShadowLoading(false));

    return true;
  };

  const handleRevealSolution = () => {
    if (!puzzle || solved !== null) return;
    setSolved(false);
    submitAttempt(false);
    const solution = puzzle.moves || [];
    setRevealedLine(solution.join(' '));
    const nextMove = solution[moveIndex];
    if (nextMove && nextMove.length >= 4) {
      try {
        const preview = new Chess(game.fen());
        preview.move({
          from: nextMove.slice(0, 2),
          to: nextMove.slice(2, 4),
          promotion: nextMove.slice(4) || 'q',
        });
        setGame(preview);
        setBoardResetKey((k) => k + 1);
      } catch {
        // Ignore invalid preview
      }
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex min-h-[calc(100vh-theme(spacing.20))] lg:h-[calc(100vh-theme(spacing.20))] flex-col lg:flex-row gap-4 p-4 lg:p-6 lg:overflow-hidden"
    >
      <div className="flex-1 flex flex-col gap-4 max-w-2xl">
        <div className="flex flex-wrap justify-between items-center gap-3 px-2">
          <div className="flex items-center gap-2">
            <Button
              variant={mode === 'curriculum' ? 'default' : 'outline'}
              size="sm"
              onClick={() => setMode('curriculum')}
            >
              <Zap className="w-4 h-4 mr-1.5" />
              SM-2 Curriculum
            </Button>
            <Button
              variant={mode === 'shadow' ? 'default' : 'outline'}
              size="sm"
              onClick={() => setMode('shadow')}
            >
              <Swords className="w-4 h-4 mr-1.5" />
              Shadow Replay
            </Button>
          </div>
          <div className="flex items-center gap-4 text-sm">
            <span className="text-xs text-muted-foreground capitalize">
              Focus: <strong>{weakestAxis.replace(/_/g, ' ')}</strong>
            </span>
            <span className="font-bold flex items-center text-primary">
              <Target className="w-4 h-4 mr-1" /> {playerRating}
            </span>
          </div>
        </div>

        <Card className="flex-1 flex items-center justify-center bg-card/50 p-4">
          {mode === 'curriculum' ? (
            loading ? (
              <Loader2 className="w-8 h-8 animate-spin" />
            ) : (
              <div className="w-full max-w-[520px]">
                <InteractiveChessboard
                  initialFen={game.fen()}
                  orientation={game.turn() === 'b' ? 'black' : 'white'}
                  onMove={handleCurriculumMove}
                  readonly={solved !== null}
                  resetKey={boardResetKey}
                />
              </div>
            )
          ) : shadowLoading && !shadow ? (
            <Loader2 className="w-8 h-8 animate-spin" />
          ) : (
            <div className="w-full max-w-[520px]">
              <InteractiveChessboard
                initialFen={shadow?.fen || 'start'}
                orientation={shadow?.orientation || 'white'}
                onMove={handleShadowMove}
                readonly={Boolean(shadow?.completed)}
                resetKey={boardResetKey}
              />
            </div>
          )}
        </Card>
      </div>

      <div className="w-full lg:w-96 shrink-0 flex flex-col gap-4">
        {error && (
          <div className="p-3 rounded-xl bg-destructive/10 border border-destructive/30 text-destructive text-xs font-medium">
            {error}
          </div>
        )}
        {mode === 'curriculum' ? (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between text-base">
                <span>{puzzle?.is_user_mistake ? 'From Your Own Game' : 'Adaptive Drill'}</span>
                {puzzle?.is_review && (
                  <span className="text-xs px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-500">SM-2 Due</span>
                )}
              </CardTitle>
            </CardHeader>
            <CardContent className="h-44 flex items-center justify-center">
              <AnimatePresence mode="wait">
                {solved === null ? (
                  <motion.div key="w" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="text-center text-muted-foreground">
                    <Target className="w-10 h-10 mx-auto mb-3 opacity-30" />
                    <p className="text-sm">Find a Stockfish-verified winning move.</p>
                  </motion.div>
                ) : solved ? (
                  <motion.div key="s" initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="text-center text-emerald-500">
                    <CheckCircle2 className="w-10 h-10 mx-auto mb-2" />
                    <h3 className="font-bold">Solved!</h3>
                    <p className="text-xs mt-1 text-muted-foreground">SM-2 review interval updated.</p>
                  </motion.div>
                ) : (
                  <motion.div key="f" initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }} className="text-center text-destructive">
                    <XCircle className="w-10 h-10 mx-auto mb-2" />
                    <h3 className="font-bold">Incorrect</h3>
                    <p className="text-xs mt-1 text-muted-foreground">
                      {revealedLine ? `Solution: ${revealedLine}` : 'Scheduled for rapid SM-2 review.'}
                    </p>
                  </motion.div>
                )}
              </AnimatePresence>
            </CardContent>
            <CardFooter className="flex gap-2">
              <Button variant="outline" className="flex-1" onClick={handleRevealSolution} disabled={solved !== null || !puzzle}>
                Reveal
              </Button>
              <Button className="flex-1" onClick={loadCurriculum}>
                Next Drill
              </Button>
            </CardFooter>
          </Card>
        ) : (
          <Card>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Swords className="w-4 h-4 text-emerald-500" />
                Shadow Replay Sparring
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-sm">
              <div className="text-xs text-muted-foreground">
                Progress: {shadow?.plies_completed ?? 0} / {shadow?.max_plies ?? 3} accurate moves
              </div>
              <p>{shadow?.feedback || 'Loading your critical blunder position...'}</p>
            </CardContent>
            <CardFooter>
              <Button className="w-full" onClick={startShadowReplay} disabled={shadowLoading}>
                Load Another Blunder
              </Button>
            </CardFooter>
          </Card>
        )}

        <Card className="flex-1 flex flex-col overflow-hidden border-primary/20">
          <CardHeader className="py-3 px-4 border-b bg-primary/5 flex flex-row items-center gap-2">
            <Bot className="w-5 h-5 text-primary" />
            <CardTitle className="text-sm">Motifs &amp; Feedback</CardTitle>
          </CardHeader>
          <ScrollArea className="flex-1 p-4 text-sm text-muted-foreground">
            {mode === 'curriculum'
              ? `Themes: ${puzzle?.themes || 'tactical calculation'}. All winning MultiPV continuations are accepted.`
              : `Motifs: ${shadow?.motifs?.join(', ') || 'critical conversion'}.`}
          </ScrollArea>
        </Card>
      </div>
    </motion.div>
  );
}

export default function PuzzlesPage() {
  return (
    <Suspense fallback={<div className="p-8 text-center text-muted-foreground">Loading drills...</div>}>
      <PuzzlesInner />
    </Suspense>
  );
}

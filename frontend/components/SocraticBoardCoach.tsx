'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useSearchParams } from 'next/navigation';
import {
  Bot,
  BrainCircuit,
  Lightbulb,
  Loader2,
  Send,
  Sparkles,
  Swords,
  CheckCircle2,
  RotateCcw,
} from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import InteractiveChessboard, { BoardArrow } from '@/components/InteractiveChessboard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

interface SocraticTurn {
  id: string;
  role: 'coach' | 'student' | 'system';
  message: string;
  candidate_move_uci?: string;
  candidate_move_san?: string;
  refutation_pv?: string[];
  board_annotations?: { arrows?: BoardArrow[]; highlights?: string[] };
  provider?: string;
}

interface SocraticSessionData {
  id: string;
  game_id?: string | null;
  mistake_id?: string | null;
  fen: string;
  played_san?: string | null;
  best_move_san?: string | null;
  motifs: string[];
  board_annotations: { arrows?: BoardArrow[]; highlights?: string[] };
  hint_level: number;
  status: string;
  shadow_replay_unlocked: boolean;
  turns: SocraticTurn[];
}

export default function SocraticBoardCoach() {
  const searchParams = useSearchParams();
  const gameId = searchParams.get('gameId');
  const plyParam = searchParams.get('ply');
  const fenParam = searchParams.get('fen');

  const [session, setSession] = useState<SocraticSessionData | null>(null);
  const [boardFen, setBoardFen] = useState<string>('start');
  const [boardResetKey, setBoardResetKey] = useState<number>(0);
  const [arrows, setArrows] = useState<BoardArrow[]>([]);
  const [highlights, setHighlights] = useState<string[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [input, setInput] = useState<string>('');
  const [error, setError] = useState<string>('');

  const applySessionState = (data: SocraticSessionData) => {
    setSession(data);
    setBoardFen(data.fen);
    const lastCoachTurn = [...(data.turns || [])].reverse().find((t) => t.role === 'coach');
    const ann = lastCoachTurn?.board_annotations || data.board_annotations || {};
    setArrows(ann.arrows || []);
    setHighlights(ann.highlights || []);
  };

  const startSession = useCallback(async (opts?: { autoPickWeakness?: boolean }) => {
    setLoading(true);
    setError('');
    try {
      const payload: Record<string, string | number | boolean> = {};
      if (gameId && plyParam && !opts?.autoPickWeakness) {
        payload.game_id = gameId;
        payload.ply = Number(plyParam);
      } else if (fenParam && !opts?.autoPickWeakness) {
        payload.fen = fenParam;
      } else {
        payload.auto_pick_weakness = true;
      }

      const res = await fetch('/api/backend/api/coach-ai/sessions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Could not start Socratic coaching session');
      }
      const data: SocraticSessionData = await res.json();
      applySessionState(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load Socratic session');
    } finally {
      setLoading(false);
    }
  }, [fenParam, gameId, plyParam]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void startSession();
    }, 0);
    return () => clearTimeout(timer);
  }, [startSession]);

  const handleCandidateMove = (source: string, target: string, piece: string) => {
    if (!session || submitting) return false;
    const isPawnPromo =
      piece.toUpperCase().endsWith('P') && (target[1] === '8' || target[1] === '1');
    const uci = `${source}${target}${isPawnPromo ? 'q' : ''}`;

    setSubmitting(true);
    setError('');
    fetch(`/api/backend/api/coach-ai/sessions/${session.id}/move`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ uci }),
    })
      .then(async (res) => {
        const data = await res.json();
        if (!res.ok) throw new Error(data.detail || 'Move evaluation failed');
        applySessionState(data.session);
        // Reset board back to puzzle/question FEN after slight delay if wrong so student can try again
        if (!data.evaluation?.is_accepted) {
          setTimeout(() => {
            setBoardFen(data.session.fen);
            setBoardResetKey((k) => k + 1);
          }, 750);
        }
      })
      .catch((err) => setError(err?.message || 'Failed to evaluate move'))
      .finally(() => setSubmitting(false));

    return true;
  };

  const handleChatOrHint = async (messageText?: string, requestHint = false) => {
    if (!session || submitting) return;
    setSubmitting(true);
    setError('');
    try {
      const res = await fetch(`/api/backend/api/coach-ai/sessions/${session.id}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message: messageText,
          request_hint: requestHint,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Coach request failed');
      applySessionState(data.session);
      if (!requestHint) setInput('');
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Coach request failed');
    } finally {
      setSubmitting(false);
    }
  };

  const turnColor = boardFen.split(' ')[1] === 'b' ? 'black' : 'white';

  return (
    <div className="flex flex-col lg:flex-row gap-6 max-w-7xl mx-auto p-4 sm:p-8 min-h-[calc(100vh-theme(spacing.20))] lg:h-[calc(100vh-theme(spacing.20))]">
      {/* Left: Interactive Board-in-Loop */}
      <div className="lg:w-[520px] shrink-0 flex flex-col gap-4">
        <Card className="border shadow-sm">
          <CardHeader className="py-3 px-4 border-b flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-base flex items-center gap-2">
                <BrainCircuit className="w-4 h-4 text-indigo-500" />
                Socratic Board Sandbox
              </CardTitle>
              <p className="text-xs text-muted-foreground mt-0.5">
                Drag a candidate move onto the board to test it live against Stockfish.
              </p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => startSession({ autoPickWeakness: true })}
              title="Load another critical mistake"
            >
              <RotateCcw className="w-4 h-4 mr-1" />
              Next Spot
            </Button>
          </CardHeader>
          <CardContent className="p-4">
            {loading ? (
              <div className="aspect-square flex items-center justify-center text-muted-foreground">
                <Loader2 className="w-6 h-6 animate-spin mr-2" />
                Preparing position...
              </div>
            ) : (
              <InteractiveChessboard
                initialFen={boardFen}
                orientation={turnColor}
                arrows={arrows}
                highlights={highlights}
                resetKey={boardResetKey}
                onMove={handleCandidateMove}
              />
            )}

            {session && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex flex-wrap gap-1.5">
                  {(session.motifs.length > 0 ? session.motifs : ['positional_precision']).map((m) => (
                    <span
                      key={m}
                      className="px-2.5 py-1 rounded-full bg-amber-500/15 text-amber-600 dark:text-amber-400 font-medium capitalize"
                    >
                      {m.replace(/_/g, ' ')}
                    </span>
                  ))}
                </div>
                {session.shadow_replay_unlocked && (
                  <Link
                    href={`/puzzles?mode=shadow${session.mistake_id ? `&mistakeId=${session.mistake_id}` : ''}`}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 text-white font-semibold hover:bg-emerald-700 transition-colors"
                  >
                    <Swords className="w-3.5 h-3.5" />
                    Launch Shadow Replay
                  </Link>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Right: Socratic Dialogue */}
      <Card className="flex-1 flex flex-col min-h-0 border shadow-sm">
        <CardHeader className="py-4 border-b bg-muted/20 flex flex-row items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-indigo-500/10 flex items-center justify-center">
              <Bot className="w-5 h-5 text-indigo-500" />
            </div>
            <div>
              <CardTitle className="text-base">CoachMate AI — Socratic Tutor</CardTitle>
              <p className="text-xs text-muted-foreground">
                {session?.played_san
                  ? `Reviewing your move ${session.played_san} • Grounded by Stockfish MultiPV`
                  : 'Guided discovery mode • Grounded by Stockfish MultiPV'}
              </p>
            </div>
          </div>
          {session?.status === 'solved' && (
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-600">
              <CheckCircle2 className="w-3.5 h-3.5" /> Solved
            </span>
          )}
        </CardHeader>

        <CardContent className="flex-1 overflow-y-auto p-5 space-y-4">
          {error && (
            <div className="p-3 rounded-lg bg-destructive/10 text-destructive text-sm">{error}</div>
          )}

          {session?.turns.map((turn) => (
            <div
              key={turn.id}
              className={`flex flex-col gap-1 ${turn.role === 'student' ? 'items-end' : 'items-start'}`}
            >
              <div
                className={`p-4 rounded-2xl max-w-[88%] text-sm leading-relaxed ${
                  turn.role === 'student'
                    ? 'bg-primary text-primary-foreground rounded-tr-sm'
                    : 'bg-muted rounded-tl-sm'
                }`}
              >
                <ReactMarkdown>{turn.message}</ReactMarkdown>
                {turn.refutation_pv && turn.refutation_pv.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-border/50 text-xs font-mono text-muted-foreground">
                    Engine PV: {turn.refutation_pv.slice(0, 5).join(' ')}
                  </div>
                )}
              </div>
              <span className="text-[11px] text-muted-foreground px-1">
                {turn.role === 'student'
                  ? 'You'
                  : `CoachMate (${turn.provider || 'engine'})`}
              </span>
            </div>
          ))}

          {submitting && (
            <div className="flex items-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Calculating Stockfish refutation & response...
            </div>
          )}
        </CardContent>

        <div className="p-4 border-t bg-muted/10 space-y-3">
          <div className="flex flex-wrap gap-2">
            <Button
              variant="secondary"
              size="sm"
              disabled={!session || submitting || (session?.hint_level ?? 0) >= 2}
              onClick={() => handleChatOrHint(undefined, true)}
              className="rounded-full text-xs"
            >
              <Lightbulb className="w-3 h-3 mr-1.5 text-amber-500" />
              {(session?.hint_level ?? 0) === 0
                ? 'Give Me a Hint'
                : (session?.hint_level ?? 0) === 1
                ? 'Reveal Solution'
                : 'Solution Revealed'}
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={!session || submitting}
              onClick={() => handleChatOrHint('Why does my Chess DNA struggle in positions like this?')}
              className="rounded-full text-xs"
            >
              <Sparkles className="w-3 h-3 mr-1.5 text-indigo-500" />
              Connect to My Chess DNA
            </Button>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (input.trim()) handleChatOrHint(input.trim(), false);
            }}
            className="flex gap-2"
          >
            <Input
              placeholder="Ask why a square is weak, or drag a move on the board..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={!session || submitting}
              className="flex-1 bg-background"
            />
            <Button type="submit" size="icon" disabled={!session || submitting || !input.trim()}>
              <Send className="w-4 h-4" />
            </Button>
          </form>
        </div>
      </Card>
    </div>
  );
}

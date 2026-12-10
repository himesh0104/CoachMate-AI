'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { motion } from 'framer-motion';
import { Globe, Info, Loader2 } from 'lucide-react';
import OtbScannerCard from '@/components/OtbScannerModal';
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';

const SAMPLE_PGN = `[Event "CoachMate Sample Game"]
[Site "ChessNova Arena"]
[White "Student"]
[Black "Opponent"]
[Result "0-1"]
[ECO "C50"]
[Opening "Italian Game"]

1. e4 {[%clk 0:05:00]} e5 {[%clk 0:05:00]} 2. Nf3 {[%clk 0:04:55]} Nc6 {[%clk 0:04:54]} 3. Bc4 {[%clk 0:04:48]} Bc5 {[%clk 0:04:46]} 4. O-O {[%clk 0:04:40]} Nf6 {[%clk 0:04:38]} 5. d3 {[%clk 0:04:30]} d6 {[%clk 0:04:28]} 6. Bg5 {[%clk 0:04:15]} h6 {[%clk 0:04:10]} 7. Bh4 {[%clk 0:03:55]} g5 {[%clk 0:03:50]} 8. Nxg5 {[%clk 0:01:20]} hxg5 {[%clk 0:03:40]} 9. Bxg5 {[%clk 0:01:10]} Rg8 {[%clk 0:03:25]} 10. Bh4 {[%clk 0:00:55]} Bh3 {[%clk 0:03:15]} 11. g3 {[%clk 0:00:45]} Bxf1 {[%clk 0:03:05]} 0-1`;

export default function AnalyzePage() {
  const [pgn, setPgn] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const [lichessUsername, setLichessUsername] = useState('');
  const [importingLichess, setImportingLichess] = useState(false);

  const [chesscomUsername, setChesscomUsername] = useState('');
  const [importingChesscom, setImportingChesscom] = useState(false);

  const [syncMessage, setSyncMessage] = useState('');
  const [syncedGameId, setSyncedGameId] = useState<string | null>(null);
  const router = useRouter();

  const handleAnalyze = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const response = await fetch('/api/chess/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pgn, source: 'manual' }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || 'Failed to import game');
      }
      router.push(`/analyze/${data.gameId}`);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'An error occurred');
      setLoading(false);
    }
  };

  const handleLichessImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setImportingLichess(true);
    setError('');
    setSyncMessage('');
    setSyncedGameId(null);
    try {
      const res = await fetch('/api/backend/api/chess/import_lichess', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: lichessUsername.trim(), max_games: 3 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Lichess sync failed');
      setSyncMessage(data.message);
      const targetId = data.game_ids?.[0] || data.existing_game_ids?.[0] || null;
      if (data.game_ids?.length > 0) {
        router.push(`/analyze/${data.game_ids[0]}`);
      } else if (targetId) {
        setSyncedGameId(targetId);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Lichess sync failed');
    } finally {
      setImportingLichess(false);
    }
  };

  const handleChesscomImport = async (e: React.FormEvent) => {
    e.preventDefault();
    setImportingChesscom(true);
    setError('');
    setSyncMessage('');
    setSyncedGameId(null);
    try {
      const res = await fetch('/api/backend/api/chess/import_chesscom', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username: chesscomUsername.trim(), max_games: 3 }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Chess.com sync failed');
      setSyncMessage(data.message);
      const targetId = data.game_ids?.[0] || data.existing_game_ids?.[0] || null;
      if (data.game_ids?.length > 0) {
        router.push(`/analyze/${data.game_ids[0]}`);
      } else if (targetId) {
        setSyncedGameId(targetId);
      }
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Chess.com sync failed');
    } finally {
      setImportingChesscom(false);
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="py-8 px-4 sm:px-8 max-w-6xl mx-auto space-y-8"
    >
      <div className="flex flex-col gap-2">
        <h1 className="text-3xl font-bold">Ingest &amp; Analyze</h1>
        <p className="text-muted-foreground">
          Paste PGNs, auto-sync from Lichess or Chess.com, or digitize a physical over-the-board match.
        </p>
      </div>

      {syncMessage && (
        <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-sm font-medium flex flex-wrap items-center justify-between gap-2">
          <span>{syncMessage}</span>
          {syncedGameId && (
            <Button size="sm" variant="outline" onClick={() => router.push(`/analyze/${syncedGameId}`)}>
              Open Latest Synced Game
            </Button>
          )}
        </div>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-destructive/10 border border-destructive/30 text-destructive text-sm font-medium">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <Card>
          <form onSubmit={handleAnalyze}>
            <CardHeader className="flex flex-row items-start justify-between gap-2">
              <div>
                <CardTitle>Paste PGN</CardTitle>
                <CardDescription>Supports [%clk] timestamps for time-pressure &amp; Tilt analysis.</CardDescription>
              </div>
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="text-xs shrink-0"
                onClick={() => setPgn(SAMPLE_PGN)}
              >
                Load Sample PGN
              </Button>
            </CardHeader>
            <CardContent className="space-y-4">
              <Textarea
                id="pgn"
                rows={11}
                className="font-mono text-sm"
                placeholder='[Event "Live Chess"]&#10;[Site "Chess.com"]&#10;1. e4 e5 2. Nf3 Nc6...'
                value={pgn}
                onChange={(e) => setPgn(e.target.value)}
                required
              />
            </CardContent>
            <CardFooter>
              <Button type="submit" className="w-full" disabled={loading}>
                {loading && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                {loading ? 'Queuing Stockfish MultiPV...' : 'Analyze PGN'}
              </Button>
            </CardFooter>
          </form>
        </Card>

        <div className="space-y-6">
          <Card>
            <form onSubmit={handleLichessImport}>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg flex items-center gap-2">
                  <Globe className="w-4 h-4 text-indigo-500" />
                  Sync from Lichess
                </CardTitle>
                <CardDescription>Fetches recent games with clock timestamps &amp; ECO openings.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex rounded-md shadow-sm">
                  <span className="inline-flex items-center rounded-l-md border border-r-0 border-input bg-muted px-3 text-muted-foreground text-xs">
                    lichess.org/@/
                  </span>
                  <Input
                    type="text"
                    className="rounded-l-none"
                    placeholder="username"
                    value={lichessUsername}
                    onChange={(e) => setLichessUsername(e.target.value)}
                    required
                  />
                </div>
              </CardContent>
              <CardFooter>
                <Button variant="outline" type="submit" className="w-full" disabled={importingLichess}>
                  {importingLichess && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                  {importingLichess ? 'Syncing Lichess...' : 'Sync Lichess Games'}
                </Button>
              </CardFooter>
            </form>
          </Card>

          <Card>
            <form onSubmit={handleChesscomImport}>
              <CardHeader className="pb-3">
                <CardTitle className="text-lg flex items-center gap-2">
                  <Globe className="w-4 h-4 text-emerald-500" />
                  Sync from Chess.com
                </CardTitle>
                <CardDescription>Pulls your latest public monthly archives automatically.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex rounded-md shadow-sm">
                  <span className="inline-flex items-center rounded-l-md border border-r-0 border-input bg-muted px-3 text-muted-foreground text-xs">
                    chess.com/member/
                  </span>
                  <Input
                    type="text"
                    className="rounded-l-none"
                    placeholder="username"
                    value={chesscomUsername}
                    onChange={(e) => setChesscomUsername(e.target.value)}
                    required
                  />
                </div>
              </CardContent>
              <CardFooter>
                <Button variant="outline" type="submit" className="w-full" disabled={importingChesscom}>
                  {importingChesscom && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                  {importingChesscom ? 'Syncing Chess.com...' : 'Sync Chess.com Games'}
                </Button>
              </CardFooter>
            </form>
          </Card>

          <Card className="bg-primary/5 border-primary/20">
            <CardHeader className="pb-2">
              <CardTitle className="text-sm flex items-center text-primary">
                <Info className="w-4 h-4 mr-2" />
                3-Layer Cognitive Pipeline
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="text-xs text-muted-foreground space-y-1.5 list-disc list-inside">
                <li>Stockfish MultiPV evaluates every move &amp; builds winning-chance graphs.</li>
                <li>Bitboard detectors tag forks, pins, skewers, back-rank &amp; king safety.</li>
                <li>Scikit-Learn updates your 6-axis Chess DNA &amp; generates Shadow Replay drills.</li>
              </ul>
            </CardContent>
          </Card>
        </div>
      </div>

      <OtbScannerCard />
    </motion.div>
  );
}

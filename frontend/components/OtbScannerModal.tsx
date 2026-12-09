'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';
import { Chess } from 'chess.js';
import { Camera, CheckCircle2, Loader2, Sparkles, Upload } from 'lucide-react';
import InteractiveChessboard from '@/components/InteractiveChessboard';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';

const PIECE_PALETTE = [
  { label: 'Empty', code: '' },
  { label: '♔', code: 'wK' },
  { label: '♕', code: 'wQ' },
  { label: '♖', code: 'wR' },
  { label: '♗', code: 'wB' },
  { label: '♘', code: 'wN' },
  { label: '♙', code: 'wP' },
  { label: '♚', code: 'bK' },
  { label: '♛', code: 'bQ' },
  { label: '♜', code: 'bR' },
  { label: '♝', code: 'bB' },
  { label: '♞', code: 'bN' },
  { label: '♟', code: 'bP' },
];

export default function OtbScannerCard() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [turn, setTurn] = useState<'w' | 'b'>('w');
  const orientation: 'white' | 'black' = 'white';
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState<{
    fen: string;
    method: string;
    warped_preview_base64: string;
    warnings: string[];
  } | null>(null);
  const [editedFen, setEditedFen] = useState('');
  const [selectedBrush, setSelectedBrush] = useState<string>('wQ');
  const [error, setError] = useState('');

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setScanning(true);
    setError('');
    try {
      const form = new FormData();
      form.append('file', file);
      form.append('turn', turn);
      form.append('orientation', orientation);

      const res = await fetch('/api/backend/api/vision/scan-board', {
        method: 'POST',
        body: form,
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Board scan failed');
      setScanResult(data);
      setEditedFen(data.fen);
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : 'Failed to digitize board photo');
    } finally {
      setScanning(false);
    }
  };

  const handleSquareEdit = (square: string) => {
    if (!editedFen) return;
    try {
      const chess = new Chess(editedFen);
      if (!selectedBrush) {
        chess.remove(square as Parameters<Chess['remove']>[0]);
      } else {
        const color = selectedBrush[0] as 'w' | 'b';
        const type = selectedBrush[1].toLowerCase() as 'p' | 'n' | 'b' | 'r' | 'q' | 'k';
        chess.put({ type, color }, square as Parameters<Chess['put']>[1]);
      }
      setEditedFen(chess.fen());
    } catch {
      // Allow partial placement edits gracefully via direct FEN input
    }
  };

  return (
    <Card className="border shadow-sm">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Camera className="w-5 h-5 text-indigo-500" />
          Physical OTB Board Scanner
        </CardTitle>
        <CardDescription>
          Snap or upload an over-the-board chessboard photo. OpenCV perspective-warps it into a verified FEN for instant Socratic coaching.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        <form onSubmit={handleScan} className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div className="md:col-span-2 space-y-2">
            <Label htmlFor="otb-photo">Board Photo / Camera</Label>
            <Input
              id="otb-photo"
              type="file"
              accept="image/*"
              capture="environment"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              required
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="otb-turn">Side to Move</Label>
            <select
              id="otb-turn"
              value={turn}
              onChange={(e) => setTurn(e.target.value as 'w' | 'b')}
              className="w-full h-10 rounded-md border border-input bg-background px-3 text-sm"
            >
              <option value="w">White to Move</option>
              <option value="b">Black to Move</option>
            </select>
          </div>
          <Button type="submit" disabled={!file || scanning} className="w-full">
            {scanning ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Upload className="w-4 h-4 mr-2" />}
            {scanning ? 'Digitizing...' : 'Scan Board'}
          </Button>
        </form>

        {error && <div className="text-sm text-destructive font-medium">{error}</div>}

        {scanResult && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 pt-4 border-t">
            <div className="space-y-2">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                Warped 512×512 OpenCV View ({scanResult.method})
              </div>
              <img
                src={`data:image/jpeg;base64,${scanResult.warped_preview_base64}`}
                alt="Warped chessboard"
                className="w-full max-w-sm rounded-xl border shadow-sm"
              />
              {scanResult.warnings?.map((w, i) => (
                <p key={i} className="text-xs text-amber-600 dark:text-amber-400">
                  {w}
                </p>
              ))}
            </div>

            <div className="space-y-3">
              <div className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                1-Click FEN Verifier (Select piece & click square to adjust)
              </div>
              <div className="flex flex-wrap gap-1">
                {PIECE_PALETTE.map((p) => (
                  <button
                    key={p.label}
                    type="button"
                    onClick={() => setSelectedBrush(p.code)}
                    className={`px-2 py-1 text-sm rounded border ${
                      selectedBrush === p.code
                        ? 'bg-primary text-primary-foreground border-primary'
                        : 'bg-muted hover:bg-accent'
                    }`}
                  >
                    {p.label}
                  </button>
                ))}
              </div>
              <div className="max-w-sm">
                <InteractiveChessboard
                  initialFen={editedFen}
                  readonly={true}
                  orientation={orientation}
                  onSquareSelect={handleSquareEdit}
                />
              </div>
              <Input
                value={editedFen}
                onChange={(e) => setEditedFen(e.target.value)}
                className="font-mono text-xs"
              />
              <Button
                type="button"
                onClick={() => router.push(`/coach-ai?fen=${encodeURIComponent(editedFen)}`)}
                className="w-full"
              >
                <Sparkles className="w-4 h-4 mr-2" />
                Launch Socratic Coach on This Position
                <CheckCircle2 className="w-4 h-4 ml-2" />
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

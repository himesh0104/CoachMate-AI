'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { User, BrainCircuit, Activity, RefreshCw, Flame, BookOpen, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';

interface RepertoireItem {
  eco: string;
  name: string;
  games_played: number;
  average_performance: number;
  average_eval_after_12?: number;
  collapse_rate?: number;
}

interface TriggerItem {
  title: string;
  severity: string;
  detail: string;
}

interface ProfileData {
  username?: string;
  display_name?: string;
  rating_estimate?: number;
  total_games_analyzed?: number;
  average_accuracy?: number;
  average_acpl?: number;
  tilt_index?: number;
  weakest_axis?: string;
  chess_dna?: Record<string, number>;
  behavioral_triggers?: TriggerItem[];
  top_motifs?: Record<string, number>;
  repertoires?: RepertoireItem[];
}

export default function ProfilePage() {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);
  const [recomputing, setRecomputing] = useState(false);
  const [error, setError] = useState('');

  const loadProfile = useCallback(async () => {
    setError('');
    try {
      const res = await fetch('/api/backend/api/profile', { cache: 'no-store' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Could not load Cognitive Chess DNA profile');
      }
      const data: ProfileData = await res.json();
      setProfile(data);
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load profile');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadProfile();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadProfile]);

  const handleRecompute = async () => {
    setRecomputing(true);
    setError('');
    try {
      const res = await fetch('/api/backend/api/profile/recompute', { method: 'POST' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Failed to recompute Chess DNA');
      }
      await loadProfile();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Recompute failed');
    } finally {
      setRecomputing(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center text-muted-foreground">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" />
        Loading Cognitive Chess DNA...
      </div>
    );
  }

  const dna = profile?.chess_dna || {};
  const triggers = profile?.behavioral_triggers || [];
  const repertoires = profile?.repertoires || [];
  const motifs = Object.entries(profile?.top_motifs || {});

  return (
    <div className="py-8 px-4 sm:px-8 max-w-5xl mx-auto space-y-8">
      <div className="flex flex-col sm:flex-row justify-between sm:items-center gap-4 bg-card p-6 rounded-2xl shadow-sm border">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <User className="w-6 h-6 text-indigo-500" />
            {profile?.display_name || profile?.username || 'Player'} — Chess DNA
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            Rating Estimate: <strong>{profile?.rating_estimate ?? 1200}</strong> • Focus Axis:{' '}
            <strong className="capitalize">{(profile?.weakest_axis || 'tactical_vision').replace(/_/g, ' ')}</strong>
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={handleRecompute} disabled={recomputing}>
          <RefreshCw className={`w-4 h-4 mr-2 ${recomputing ? 'animate-spin' : ''}`} />
          {recomputing ? 'Recomputing...' : 'Recompute Chess DNA'}
        </Button>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-destructive/10 border border-destructive/30 text-destructive text-sm font-medium">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-card p-6 rounded-2xl border space-y-2">
          <div className="text-xs uppercase text-muted-foreground">Games Analyzed</div>
          <div className="text-3xl font-bold flex items-center gap-2">
            <Activity className="w-6 h-6 text-indigo-500" />
            {profile?.total_games_analyzed ?? 0}
          </div>
        </div>
        <div className="bg-card p-6 rounded-2xl border space-y-2">
          <div className="text-xs uppercase text-muted-foreground">Average Accuracy</div>
          <div className="text-3xl font-bold">{profile?.average_accuracy ?? 0}%</div>
        </div>
        <div className="bg-card p-6 rounded-2xl border space-y-2">
          <div className="text-xs uppercase text-muted-foreground">Tilt Cascade Index</div>
          <div className="text-3xl font-bold">{profile?.tilt_index ?? 1.0}x</div>
        </div>
      </div>

      <div className="bg-card p-6 rounded-2xl border space-y-4">
        <h2 className="text-lg font-bold flex items-center gap-2">
          <BrainCircuit className="w-5 h-5 text-purple-500" />
          6-Axis Cognitive Matrix
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {Object.entries(dna).map(([axis, score]) => (
            <div key={axis} className="p-4 rounded-xl bg-muted/40 border">
              <div className="text-xs uppercase text-muted-foreground">{axis.replace(/_/g, ' ')}</div>
              <div className="text-2xl font-bold mt-1">{String(score)} / 100</div>
            </div>
          ))}
        </div>
      </div>

      {(triggers.length > 0 || motifs.length > 0) && (
        <div className="bg-card p-6 rounded-2xl border space-y-4">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <Flame className="w-5 h-5 text-amber-500" />
            Behavioral Triggers &amp; Recurring Motifs
          </h2>
          {triggers.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {triggers.map((t, i) => (
                <div key={i} className="p-4 rounded-xl bg-muted/40 border">
                  <div className="flex items-center justify-between mb-1">
                    <span className="font-semibold text-sm">{t.title}</span>
                    <span className="text-[11px] uppercase px-2 py-0.5 rounded bg-amber-500/15 text-amber-600 dark:text-amber-400">
                      {t.severity}
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground">{t.detail}</p>
                </div>
              ))}
            </div>
          )}
          {motifs.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {motifs.map(([motif, count]) => (
                <span key={motif} className="px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 text-xs font-medium capitalize">
                  {motif.replace(/_/g, ' ')} ({count})
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="bg-card p-6 rounded-2xl border space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-emerald-500" />
            Opening Repertoire Telemetry
          </h2>
          <Link href="/analyze" className="text-xs font-medium text-primary hover:underline">
            Import More Games →
          </Link>
        </div>
        {repertoires.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            Analyze games with ECO opening headers to track your repertoire accuracy and collapse rate.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b text-xs text-muted-foreground">
                  <th className="py-2 pr-4">ECO</th>
                  <th className="py-2 pr-4">Opening</th>
                  <th className="py-2 pr-4">Games</th>
                  <th className="py-2 pr-4">Avg Accuracy</th>
                  <th className="py-2">Collapse Rate</th>
                </tr>
              </thead>
              <tbody className="divide-y">
                {repertoires.map((r) => (
                  <tr key={`${r.eco}-${r.name}`}>
                    <td className="py-2.5 pr-4 font-mono text-xs">{r.eco}</td>
                    <td className="py-2.5 pr-4 font-medium">{r.name}</td>
                    <td className="py-2.5 pr-4">{r.games_played}</td>
                    <td className="py-2.5 pr-4">{r.average_performance}%</td>
                    <td className="py-2.5">{Math.round((r.collapse_rate || 0) * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

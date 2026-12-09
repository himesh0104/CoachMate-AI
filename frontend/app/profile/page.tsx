'use client';

import { useEffect, useState } from 'react';
import { User, BrainCircuit, Activity } from 'lucide-react';

interface ProfileData {
  rating_estimate?: number;
  total_games_analyzed?: number;
  average_accuracy?: number;
  tilt_index?: number;
  chess_dna?: Record<string, number>;
}

export default function ProfilePage() {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/backend/api/profile', { cache: 'no-store' })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => setProfile(data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="p-8 text-center text-muted-foreground">Loading Cognitive Chess DNA...</div>;
  }

  const dna = profile?.chess_dna || {};

  return (
    <div className="py-8 px-8 max-w-5xl mx-auto space-y-8">
      <div className="flex justify-between items-center bg-card p-6 rounded-2xl shadow-sm border">
        <h1 className="text-2xl font-bold flex items-center gap-2">
          <User className="w-6 h-6 text-indigo-500" />
          Player Profile &amp; Chess DNA
        </h1>
        <span className="text-sm text-muted-foreground">
          Rating Estimate: <strong>{profile?.rating_estimate ?? 1200}</strong>
        </span>
      </div>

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
    </div>
  );
}

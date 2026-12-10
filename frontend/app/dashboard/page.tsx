import { redirect } from 'next/navigation';
import Link from 'next/link';
import { SignJWT } from 'jose';
import {
  Trophy,
  Target,
  Swords,
  AlertTriangle,
  BrainCircuit,
  TrendingUp,
  Activity,
  ChevronRight,
  Zap,
  Flame,
} from 'lucide-react';
import StatCard from '@/components/StatCard';
import { RatingChart, WeaknessRadar } from '@/components/Charts';
import { auth } from '@/auth';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { FadeIn, StaggerContainer, StaggerItem } from '@/components/FadeIn';

const RAW_BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
const BACKEND_URL = RAW_BACKEND_URL.replace('://localhost:', '://127.0.0.1:').replace(/\/$/, '');

interface ProfileTrigger {
  title: string;
  severity: string;
  detail: string;
}

interface RecentGameSummary {
  id: string;
  white?: string;
  black?: string;
  opening?: string;
  source: string;
  accuracy?: number;
  status: string;
}

interface RatingHistoryPoint {
  label: string;
  rating_estimate: number;
}

async function fetchBackendProfile(userId: string, role: string = 'player') {
  const secret = process.env.AUTH_SECRET;
  if (!secret) return null;
  try {
    const token = await new SignJWT({ sub: userId, role })
      .setProtectedHeader({ alg: 'HS256' })
      .setIssuedAt()
      .setExpirationTime('2m')
      .sign(new TextEncoder().encode(secret));

    const res = await fetch(`${BACKEND_URL.replace(/\/$/, '')}/api/profile`, {
      headers: { Authorization: `Bearer ${token}` },
      cache: 'no-store',
    });
    if (!res.ok) return null;
    return await res.json();
  } catch {
    return null;
  }
}

export default async function DashboardPage() {
  const session = await auth();
  if (!session?.user) {
    redirect('/');
  }

  const profile = await fetchBackendProfile(session.user.id, (session.user as { role?: string }).role || 'player');
  const gamesAnalyzed = profile?.total_games_analyzed ?? 0;
  const hasGames = gamesAnalyzed > 0 || (profile?.recent_games?.length ?? 0) > 0;
  const ratingHistory = profile?.rating_history || [];

  const ratingData = {
    labels: ratingHistory.length > 0 ? ratingHistory.map((r: RatingHistoryPoint) => r.label) : ['G1', 'G2', 'G3'],
    datasets: [
      {
        label: 'Estimated Rating',
        data:
          ratingHistory.length > 0
            ? ratingHistory.map((r: RatingHistoryPoint) => r.rating_estimate)
            : [1200, 1200, 1200],
        borderColor: 'rgb(79, 70, 229)',
        backgroundColor: 'rgba(79, 70, 229, 0.35)',
        tension: 0.3,
      },
    ],
  };

  const dna = profile?.chess_dna || {
    tactical_vision: 50,
    opening_repertoire: 50,
    middlegame_strategy: 50,
    endgame_conversion: 50,
    king_safety: 50,
    time_management: 50,
  };

  const dnaRadarData = {
    labels: ['Tactical Vision', 'Opening', 'Middlegame', 'Endgame', 'King Safety', 'Time Mgt'],
    datasets: [
      {
        label: 'Cognitive Chess DNA (Strength)',
        data: [
          dna.tactical_vision,
          dna.opening_repertoire,
          dna.middlegame_strategy,
          dna.endgame_conversion,
          dna.king_safety,
          dna.time_management,
        ],
        backgroundColor: 'rgba(99, 102, 241, 0.25)',
        borderColor: 'rgb(99, 102, 241)',
        borderWidth: 2,
      },
    ],
  };

  const triggers = profile?.behavioral_triggers || [];
  const recentGames = profile?.recent_games || [];
  const weakestAxis = (profile?.weakest_axis || 'tactical_vision').replace(/_/g, ' ');

  return (
    <div className="py-8 px-8 max-w-7xl mx-auto space-y-8 overflow-hidden">
      <FadeIn delay={0.1}>
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 bg-card p-8 rounded-2xl shadow-sm border">
          <div>
            <h1 className="text-3xl font-bold">
              Welcome back, {profile?.display_name || session.user.name || 'Player'}!
            </h1>
            <p className="text-muted-foreground mt-2 flex items-center">
              <Trophy className="w-4 h-4 mr-2 text-yellow-500" />
              CoachMate Cognitive Profile • Focus Axis: <strong className="ml-1 capitalize">{weakestAxis}</strong>
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link
              href="/coach-ai"
              className="inline-flex items-center justify-center px-5 py-3 bg-indigo-600 text-white font-medium rounded-xl hover:bg-indigo-700 transition-colors shadow-sm"
            >
              <BrainCircuit className="w-5 h-5 mr-2" />
              Socratic Tutor
            </Link>
            <Link
              href="/analyze"
              className="inline-flex items-center justify-center px-5 py-3 bg-primary text-primary-foreground font-medium rounded-xl hover:bg-primary/90 transition-colors shadow-sm"
            >
              <Activity className="w-5 h-5 mr-2" />
              Analyze / Scan OTB
            </Link>
          </div>
        </div>
      </FadeIn>

      <StaggerContainer className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StaggerItem>
          <StatCard title="Rating Estimate" value={profile?.rating_estimate ?? 1200} icon={Trophy} />
        </StaggerItem>
        <StaggerItem>
          <StatCard title="Accuracy Avg" value={`${profile?.average_accuracy ?? 0}%`} icon={Target} />
        </StaggerItem>
        <StaggerItem>
          <StatCard title="Games Analyzed" value={gamesAnalyzed} icon={Activity} />
        </StaggerItem>
        <StaggerItem>
          <StatCard
            title="Tilt Cascade Index"
            value={`${profile?.tilt_index ?? 1.0}x`}
            icon={AlertTriangle}
            trend={(profile?.tilt_index ?? 1.0) >= 1.5 ? 'Elevated tilt risk' : 'Composure steady'}
            trendUp={(profile?.tilt_index ?? 1.0) < 1.5}
          />
        </StaggerItem>
      </StaggerContainer>

      <StaggerContainer className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <StaggerItem className="lg:col-span-2 flex flex-col h-96">
          <Card className="flex flex-col h-full">
            <CardHeader>
              <CardTitle className="flex items-center">
                <TrendingUp className="w-5 h-5 mr-2 text-indigo-500" />
                Performance &amp; Rating Progression
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 min-h-0 pb-6">
              {ratingHistory.length > 0 ? (
                <RatingChart data={ratingData} />
              ) : (
                <div className="h-full flex flex-col items-center justify-center text-muted-foreground">
                  <Activity className="w-12 h-12 mb-2 opacity-50" />
                  <p>Analyze your first game to unlock real longitudinal tracking.</p>
                </div>
              )}
            </CardContent>
          </Card>
        </StaggerItem>

        <StaggerItem className="flex flex-col h-96">
          <Card className="flex flex-col h-full">
            <CardHeader>
              <CardTitle className="flex items-center">
                <BrainCircuit className="w-5 h-5 mr-2 text-purple-500" />
                6-Axis Cognitive Chess DNA
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 min-h-0 pb-6">
              {hasGames ? (
                <WeaknessRadar data={dnaRadarData} />
              ) : (
                <div className="h-full flex flex-col items-center justify-center text-muted-foreground text-center px-4">
                  <BrainCircuit className="w-12 h-12 mb-2 opacity-50" />
                  <p>Sync Lichess/Chess.com or upload a PGN to build your 6-axis Chess DNA.</p>
                </div>
              )}
            </CardContent>
          </Card>
        </StaggerItem>
      </StaggerContainer>

      <StaggerContainer className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Behavioral Triggers & Blindspots */}
        <StaggerItem className="bg-indigo-950/10 dark:bg-indigo-950/30 p-6 rounded-2xl border border-indigo-200 dark:border-indigo-900/50 space-y-4">
          <h3 className="text-lg font-bold text-indigo-900 dark:text-indigo-300 flex items-center">
            <Flame className="w-5 h-5 mr-2 text-amber-500" />
            Behavioral Triggers &amp; ML Blindspots
          </h3>
          {triggers.length > 0 ? (
            <div className="space-y-3">
              {triggers.map((t: ProfileTrigger, idx: number) => (
                <div key={idx} className="bg-card p-4 rounded-xl border shadow-sm">
                  <div className="flex items-center justify-between mb-1">
                    <h4 className="font-semibold text-sm">{t.title}</h4>
                    <span className="text-[11px] uppercase font-semibold px-2 py-0.5 rounded bg-amber-500/15 text-amber-600 dark:text-amber-400">
                      {t.severity}
                    </span>
                  </div>
                  <p className="text-xs text-muted-foreground">{t.detail}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">
              No recurring behavioral clusters flagged yet. Analyze 2+ games with clock tags to surface Tilt &amp; Time-Pressure triggers.
            </p>
          )}
        </StaggerItem>

        {/* Adaptive Training Loop */}
        <StaggerItem className="bg-card p-6 rounded-2xl shadow-sm border space-y-4">
          <h3 className="text-lg font-bold flex items-center">
            <Target className="w-5 h-5 mr-2 text-emerald-500" />
            Adaptive Training Curriculum
          </h3>
          <div className="space-y-3">
            <Link
              href="/puzzles?mode=shadow"
              className="flex items-center justify-between p-4 bg-muted/50 rounded-xl hover:bg-muted transition-colors"
            >
              <div className="flex items-center">
                <div className="bg-emerald-500/10 p-2 rounded-lg mr-4">
                  <Swords className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
                </div>
                <div>
                  <h4 className="font-semibold">Shadow Replay Your Blunders</h4>
                  <p className="text-sm text-muted-foreground">
                    Spar directly from your past critical positions against Stockfish
                  </p>
                </div>
              </div>
              <ChevronRight className="w-5 h-5 text-muted-foreground" />
            </Link>
            <Link
              href="/puzzles"
              className="flex items-center justify-between p-4 bg-muted/50 rounded-xl hover:bg-muted transition-colors"
            >
              <div className="flex items-center">
                <div className="bg-purple-500/10 p-2 rounded-lg mr-4">
                  <Zap className="w-5 h-5 text-purple-600 dark:text-purple-400" />
                </div>
                <div>
                  <h4 className="font-semibold">SM-2 Spaced Repetition Drills</h4>
                  <p className="text-sm text-muted-foreground capitalize">
                    Targeted to your weakest axis: {weakestAxis}
                  </p>
                </div>
              </div>
              <ChevronRight className="w-5 h-5 text-muted-foreground" />
            </Link>
          </div>
        </StaggerItem>
      </StaggerContainer>

      {/* Recent Games */}
      <FadeIn delay={0.3}>
        <div className="bg-card rounded-2xl shadow-sm border overflow-hidden">
          <div className="p-6 border-b">
            <h3 className="text-lg font-bold">Recent Analyzed Games</h3>
          </div>
          {recentGames.length === 0 ? (
            <div className="p-8 text-center text-muted-foreground">
              No games analyzed yet. Import one or sync Lichess/Chess.com to see it here!
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-muted/50 text-muted-foreground text-sm">
                    <th className="p-4 font-medium">Players / Opening</th>
                    <th className="p-4 font-medium">Source</th>
                    <th className="p-4 font-medium">Accuracy</th>
                    <th className="p-4 font-medium">Status</th>
                    <th className="p-4 font-medium text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {recentGames.map((game: RecentGameSummary) => (
                    <tr key={game.id} className="hover:bg-muted/30 transition-colors">
                      <td className="p-4">
                        <div className="font-medium text-sm">
                          {game.white || 'White'} vs {game.black || 'Black'}
                        </div>
                        <div className="text-xs text-muted-foreground">{game.opening || 'Standard'}</div>
                      </td>
                      <td className="p-4 capitalize text-sm">{game.source}</td>
                      <td className="p-4">
                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-700 dark:text-emerald-400">
                          {game.accuracy ? `${Number(game.accuracy).toFixed(1)}%` : 'Pending'}
                        </span>
                      </td>
                      <td className="p-4 text-xs capitalize text-muted-foreground">{game.status}</td>
                      <td className="p-4 text-right">
                        <Link href={`/analyze/${game.id}`} className="text-primary hover:underline font-medium text-sm">
                          Open Workspace
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </FadeIn>
    </div>
  );
}

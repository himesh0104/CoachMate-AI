import { notFound, redirect } from 'next/navigation';
import { SignJWT } from 'jose';
import { auth } from '@/auth';
import AnalysisWorkspace from './AnalysisWorkspace';

const RAW_BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
const BACKEND_URL = RAW_BACKEND_URL.replace('://localhost:', '://127.0.0.1:').replace(/\/$/, '');

export default async function AnalyzeGamePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const session = await auth();
  if (!session?.user) {
    redirect('/');
  }

  const secret = process.env.AUTH_SECRET;
  if (!secret) {
    notFound();
  }

  const token = await new SignJWT({
    sub: session.user.id,
    role: (session.user as { role?: string }).role || 'player',
  })
    .setProtectedHeader({ alg: 'HS256' })
    .setIssuedAt()
    .setExpirationTime('2m')
    .sign(new TextEncoder().encode(secret));

  const res = await fetch(`${BACKEND_URL.replace(/\/$/, '')}/api/chess/${id}`, {
    headers: { Authorization: `Bearer ${token}` },
    cache: 'no-store',
  });

  if (!res.ok) {
    notFound();
  }

  const game = await res.json();

  return (
    <div className="flex min-h-[calc(100vh-theme(spacing.20))] lg:h-[calc(100vh-theme(spacing.20))] flex-col lg:overflow-hidden">
      <AnalysisWorkspace gameId={game.id} initialPgn={game.pgn || ''} />
    </div>
  );
}

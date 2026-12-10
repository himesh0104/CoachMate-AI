import { NextResponse } from 'next/server';
import { SignJWT } from 'jose';
import { auth } from '@/auth';

const RAW_BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
const BACKEND_URL = RAW_BACKEND_URL.replace('://localhost:', '://127.0.0.1:').replace(/\/$/, '');

export async function POST(req: Request) {
  try {
    const session = await auth();
    if (!session?.user?.id) {
      return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }

    const body = await req.json();
    const { pgn, source } = body;

    if (!pgn) {
      return NextResponse.json({ error: 'PGN is required' }, { status: 400 });
    }

    const secret = process.env.AUTH_SECRET;
    if (!secret) {
      return NextResponse.json({ error: 'AUTH_SECRET missing' }, { status: 500 });
    }

    const token = await new SignJWT({
      sub: session.user.id,
      role: (session.user as { role?: string }).role || 'player',
    })
      .setProtectedHeader({ alg: 'HS256' })
      .setIssuedAt()
      .setExpirationTime('5m')
      .sign(new TextEncoder().encode(secret));

    const upstream = await fetch(`${BACKEND_URL.replace(/\/$/, '')}/api/chess/import_game`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ pgn, source: source || 'manual' }),
    });

    const data = await upstream.json();
    if (!upstream.ok) {
      return NextResponse.json(
        { error: data?.detail || 'Failed to import game' },
        { status: upstream.status }
      );
    }

    return NextResponse.json({ gameId: data.game_id, message: data.message });
  } catch (error) {
    console.error('Import error:', error);
    return NextResponse.json({ error: 'Failed to import game' }, { status: 500 });
  }
}

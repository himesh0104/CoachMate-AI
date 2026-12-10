import { NextResponse } from 'next/server';

const RAW_BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
const BACKEND_URL = RAW_BACKEND_URL.replace('://localhost:', '://127.0.0.1:').replace(/\/$/, '');

export async function POST(req: Request) {
  try {
    const payload = await req.json();
    const upstream = await fetch(`${BACKEND_URL}/api/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    const data = await upstream.json();
    return NextResponse.json(data, { status: upstream.status });
  } catch (error: unknown) {
    return NextResponse.json(
      { detail: error instanceof Error ? error.message : 'Registration failed' },
      { status: 502 }
    );
  }
}

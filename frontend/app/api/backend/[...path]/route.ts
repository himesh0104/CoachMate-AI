import { NextRequest, NextResponse } from 'next/server';
import { SignJWT } from 'jose';
import { auth } from '@/auth';

const RAW_BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';
const BACKEND_URL = RAW_BACKEND_URL.replace('://localhost:', '://127.0.0.1:').replace(/\/$/, '');

async function signBackendToken(userId: string, role: string = 'player') {
  const secret = process.env.AUTH_SECRET;
  if (!secret) {
    throw new Error('AUTH_SECRET is not configured');
  }
  const key = new TextEncoder().encode(secret);
  return new SignJWT({ sub: userId, role })
    .setProtectedHeader({ alg: 'HS256' })
    .setIssuedAt()
    .setExpirationTime('10m')
    .sign(key);
}

async function proxyRequest(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const session = await auth();
  if (!session?.user?.id) {
    return NextResponse.json({ detail: 'Unauthorized' }, { status: 401 });
  }

  const { path } = await context.params;
  const targetPath = path.join('/');
  const search = req.nextUrl.search || '';
  const targetUrl = `${BACKEND_URL.replace(/\/$/, '')}/${targetPath}${search}`;

  const token = await signBackendToken(session.user.id, (session.user as { role?: string }).role || 'player');

  const headers = new Headers();
  headers.set('Authorization', `Bearer ${token}`);

  const contentType = req.headers.get('content-type');
  if (contentType) {
    headers.set('Content-Type', contentType);
  }
  const accept = req.headers.get('accept');
  if (accept) {
    headers.set('Accept', accept);
  }

  const method = req.method.toUpperCase();
  const hasBody = !['GET', 'HEAD'].includes(method);
  const body = hasBody ? await req.arrayBuffer() : undefined;

  try {
    const upstream = await fetch(targetUrl, {
      method,
      headers,
      body: hasBody ? body : undefined,
      cache: 'no-store',
    });

    const upstreamContentType = upstream.headers.get('content-type') || 'application/json';
    if (upstreamContentType.includes('text/event-stream')) {
      return new Response(upstream.body, {
        status: upstream.status,
        headers: {
          'Content-Type': 'text/event-stream',
          'Cache-Control': 'no-cache, no-transform',
          Connection: 'keep-alive',
        },
      });
    }

    const responseBuffer = await upstream.arrayBuffer();
    return new NextResponse(responseBuffer, {
      status: upstream.status,
      headers: {
        'Content-Type': upstreamContentType,
      },
    });
  } catch (error: unknown) {
    const message = error instanceof Error ? error.message : 'upstream unavailable';
    return NextResponse.json(
      { detail: `Backend proxy error: ${message}` },
      { status: 502 }
    );
  }
}

export const GET = proxyRequest;
export const POST = proxyRequest;
export const PUT = proxyRequest;
export const PATCH = proxyRequest;
export const DELETE = proxyRequest;

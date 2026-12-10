import { NextResponse } from 'next/server';
import { auth } from '@/auth';
import { prisma } from '@/lib/prisma';

export async function GET() {
  const session = await auth();
  if (!session?.user?.id) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
  }

  try {
    const [links, notes, assignments] = await Promise.all([
      prisma.coachStudentLink.findMany({
        where: { coachId: session.user.id },
        include: {
          student: {
            select: {
              id: true,
              name: true,
              display_name: true,
              email: true,
              rating: true,
              _count: { select: { games: true } },
            },
          },
        },
      }),
      prisma.coachNote.findMany({
        where: { coachId: session.user.id },
        orderBy: { createdAt: 'desc' },
      }),
      prisma.assignment.findMany({
        where: { coachId: session.user.id },
        orderBy: { createdAt: 'desc' },
      }),
    ]);

    return NextResponse.json({
      students: links.map((l) => ({
        id: l.student.id,
        name: l.student.display_name || l.student.name || l.student.email || 'Student',
        email: l.student.email || '',
        rating: l.student.rating,
        gamesCount: l.student._count.games,
        status: l.status,
      })),
      notes: notes.map((n) => ({
        id: n.id,
        studentId: n.studentId,
        body: n.body,
        createdAt: n.createdAt,
      })),
      assignments: assignments.map((a) => ({
        id: a.id,
        studentId: a.studentId,
        type: a.type,
        instructions: a.instructions,
        status: a.status,
        createdAt: a.createdAt,
      })),
    });
  } catch (err) {
    console.error('Coach API GET error:', err);
    return NextResponse.json({ error: 'Failed to load coach workspace' }, { status: 500 });
  }
}

export async function POST(req: Request) {
  const session = await auth();
  if (!session?.user?.id) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
  }

  try {
    const body = await req.json();
    const action = body?.action;

    if (action === 'add_student') {
      const identifier = String(body.identifier || '').trim();
      if (!identifier) {
        return NextResponse.json({ error: 'Student email or username is required' }, { status: 400 });
      }

      const student = await prisma.user.findFirst({
        where: {
          OR: [
            { email: { equals: identifier, mode: 'insensitive' } },
            { name: { equals: identifier, mode: 'insensitive' } },
          ],
        },
      });

      if (!student) {
        return NextResponse.json({ error: `No registered player found matching "${identifier}"` }, { status: 404 });
      }
      if (student.id === session.user.id) {
        return NextResponse.json({ error: 'You cannot add yourself as a student' }, { status: 400 });
      }

      const existing = await prisma.coachStudentLink.findUnique({
        where: { coachId_studentId: { coachId: session.user.id, studentId: student.id } },
      });
      if (existing) {
        return NextResponse.json({ error: 'Student is already on your roster' }, { status: 400 });
      }

      await prisma.coachStudentLink.create({
        data: {
          coachId: session.user.id,
          studentId: student.id,
          status: 'active',
        },
      });

      return NextResponse.json({ message: 'Student added to roster' });
    }

    if (action === 'save_note') {
      const studentId = String(body.studentId || '').trim();
      const noteBody = String(body.body || '').trim();
      if (!studentId || !noteBody) {
        return NextResponse.json({ error: 'Student and note content are required' }, { status: 400 });
      }

      const note = await prisma.coachNote.create({
        data: {
          coachId: session.user.id,
          studentId,
          body: noteBody,
        },
      });
      return NextResponse.json({ message: 'Note saved', note });
    }

    if (action === 'assign') {
      const studentId = String(body.studentId || '').trim();
      const type = String(body.type || 'puzzle');
      const instructions = String(body.instructions || '').trim();
      if (!studentId || !instructions) {
        return NextResponse.json({ error: 'Student and instructions are required' }, { status: 400 });
      }

      const assignment = await prisma.assignment.create({
        data: {
          coachId: session.user.id,
          studentId,
          type,
          instructions,
          status: 'assigned',
        },
      });
      return NextResponse.json({ message: 'Assignment created', assignment });
    }

    return NextResponse.json({ error: 'Unsupported action' }, { status: 400 });
  } catch (err) {
    console.error('Coach API POST error:', err);
    return NextResponse.json({ error: 'Coach action failed' }, { status: 500 });
  }
}

import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import { auth } from '@/auth';
import SocraticBoardCoach from '@/components/SocraticBoardCoach';

export default async function CoachAIPage() {
  const session = await auth();

  if (!session?.user) {
    redirect('/');
  }

  return (
    <Suspense fallback={<div className="p-8 text-center text-muted-foreground">Loading Socratic Coach...</div>}>
      <SocraticBoardCoach />
    </Suspense>
  );
}

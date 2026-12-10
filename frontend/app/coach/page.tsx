import { redirect } from 'next/navigation';
import { auth } from '@/auth';
import CoachWorkspace from '@/components/CoachWorkspace';

export default async function CoachDashboardPage() {
  const session = await auth();

  if (!session?.user) {
    redirect('/');
  }

  return <CoachWorkspace />;
}

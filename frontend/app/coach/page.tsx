import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Video, Users, BookOpen, Plus, Calendar, Activity, Link as LinkIcon, Settings, PenTool, FlipVertical, Navigation } from 'lucide-react';
import { auth } from '@/auth';
import { prisma } from '@/lib/prisma';
import { redirect } from 'next/navigation';
import InteractiveChessboard from '@/components/InteractiveChessboard';

export default async function CoachDashboardPage() {
  const session = await auth();

  if (!session?.user) {
    redirect('/');
  }

  let studentLinks: Array<{ status: string; student: { id: string; name: string | null; rating: number } }> = [];
  try {
    studentLinks = await prisma.coachStudentLink.findMany({
      where: { coachId: session.user.id },
      include: { student: true }
    });
  } catch {
    studentLinks = [];
  }

  const students = studentLinks.map(link => ({
    id: link.student.id,
    name: link.student.name || 'Unknown Student',
    rating: link.student.rating,
    status: link.status === 'active' ? 'online' : 'offline',
  }));

  return (
    <div className="py-8 px-4 sm:px-8 max-w-7xl mx-auto space-y-8 h-full flex flex-col">
      
      {/* Header */}
      <div className="flex flex-col md:flex-row justify-between md:items-end gap-4 bg-primary/5 p-8 rounded-2xl border border-primary/20 shrink-0">
        <div>
          <div className="inline-flex items-center px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-600 text-xs font-semibold mb-3 animate-pulse">
            <Video className="w-3 h-3 mr-2" />
            Room Live: 1 Student Connected
          </div>
          <h1 className="text-3xl font-bold">Coach Dashboard</h1>
          <p className="text-muted-foreground mt-2">Manage your students, assignments, and live sessions.</p>
        </div>
        <div className="flex gap-3">
          <Button variant="outline"><Settings className="w-4 h-4 mr-2"/> Settings</Button>
          <Button variant="destructive"><Video className="w-4 h-4 mr-2" /> End Session</Button>
        </div>
      </div>

      <Tabs defaultValue="roster" className="flex-1 flex flex-col min-h-0">
        <TabsList className="shrink-0 w-fit">
          <TabsTrigger value="roster">Student Roster</TabsTrigger>
          <TabsTrigger value="classroom">Live Classroom</TabsTrigger>
          <TabsTrigger value="notes">Private Notes</TabsTrigger>
        </TabsList>

        <TabsContent value="roster" className="flex-1 overflow-y-auto mt-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            <div className="lg:col-span-2 space-y-8">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between">
                  <div>
                    <CardTitle>My Students</CardTitle>
                    <CardDescription>You are currently coaching {students.length} students.</CardDescription>
                  </div>
                  <Button variant="secondary" size="sm"><Plus className="w-4 h-4 mr-2"/> Add Student</Button>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse">
                      <thead>
                        <tr className="border-b text-sm text-muted-foreground">
                          <th className="pb-3 font-medium">Student</th>
                          <th className="pb-3 font-medium">Rating</th>
                          <th className="pb-3 font-medium">Status</th>
                          <th className="pb-3 font-medium text-right">Actions</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {students.map((student) => (
                          <tr key={student.id} className="hover:bg-muted/30">
                            <td className="py-4 font-medium flex items-center">
                              <div className="w-8 h-8 rounded-full bg-muted mr-3 flex items-center justify-center font-bold text-xs">
                                {student.name.split(' ').map((n: string) => n[0]).join('')}
                              </div>
                              {student.name}
                            </td>
                            <td className="py-4 font-mono">{student.rating}</td>
                            <td className="py-4">
                              <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                                student.status === 'online' ? 'bg-emerald-500/10 text-emerald-600' :
                                student.status === 'playing' ? 'bg-blue-500/10 text-blue-600' :
                                'bg-muted text-muted-foreground'
                              }`}>
                                {student.status}
                              </span>
                            </td>
                            <td className="py-4 text-right">
                              <Button variant="ghost" size="sm">View Profile</Button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>
            </div>
            <div className="space-y-8">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center"><Calendar className="w-4 h-4 mr-2 text-primary"/> Upcoming Sessions</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="p-3 border rounded-xl hover:bg-muted/50 transition-colors">
                      <div className="flex justify-between items-start mb-1">
                        <h4 className="font-semibold text-sm">Opening Theory w/ Alice</h4>
                        <span className="text-xs font-medium text-emerald-600 bg-emerald-500/10 px-2 py-0.5 rounded-full">Today</span>
                      </div>
                      <p className="text-xs text-muted-foreground mb-3">4:00 PM - 5:00 PM</p>
                      <Button size="sm" className="w-full text-xs" variant="secondary">Prepare Board</Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="classroom" className="flex-1 overflow-hidden mt-6 flex flex-col md:flex-row gap-6">
          <Card className="flex-1 flex flex-col items-center justify-center bg-card/50">
            <div className="w-full max-w-[600px] p-4">
              <InteractiveChessboard initialFen="start" readonly={false} />
            </div>
          </Card>
          <Card className="w-full md:w-80 shrink-0 p-4 space-y-4">
            <h3 className="font-bold border-b pb-2">Board Drawer</h3>
            <div className="grid grid-cols-2 gap-2">
              <Button variant="outline" size="sm" className="w-full justify-start"><PenTool className="w-4 h-4 mr-2"/> Draw Arrows</Button>
              <Button variant="outline" size="sm" className="w-full justify-start"><FlipVertical className="w-4 h-4 mr-2"/> Flip Board</Button>
              <Button variant="outline" size="sm" className="w-full justify-start"><Navigation className="w-4 h-4 mr-2"/> Clear Arrows</Button>
            </div>
            <div className="border-t pt-4 mt-4">
              <h3 className="font-bold mb-2">Live Chat</h3>
              <div className="h-32 bg-muted rounded-md p-2 text-sm overflow-y-auto mb-2">
                <p><span className="font-semibold text-primary">Student:</span> Why not Nd5 here?</p>
              </div>
              <div className="flex gap-2">
                <Input placeholder="Type to student..." className="h-8" />
                <Button size="sm">Send</Button>
              </div>
            </div>
          </Card>
        </TabsContent>

        <TabsContent value="notes" className="flex-1 overflow-y-auto mt-6">
          <Card className="max-w-3xl">
            <CardHeader>
              <CardTitle>Private Coach Notes</CardTitle>
              <CardDescription>These notes are never visible to the student.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Select Student</label>
                <select className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm">
                  {students.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
                </select>
              </div>
              <Textarea 
                placeholder="Add private observations about their playstyle, weaknesses, and temperament..." 
                className="min-h-[200px]" 
                defaultValue="Alice struggles with calculation depth when the position is closed. We should focus on strategic maneuvering."
              />
              <Button>Save Notes</Button>
            </CardContent>
          </Card>
        </TabsContent>

      </Tabs>
    </div>
  );
}

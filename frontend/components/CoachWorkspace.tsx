'use client';

import { useCallback, useEffect, useState } from 'react';
import {
  Calendar,
  FlipVertical,
  Loader2,
  Navigation,
  Plus,
  RotateCcw,
  Send,
  Users,
} from 'lucide-react';
import InteractiveChessboard, { BoardArrow } from '@/components/InteractiveChessboard';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';

interface StudentItem {
  id: string;
  name: string;
  email: string;
  rating: number;
  gamesCount: number;
  status: string;
}

interface NoteItem {
  id: string;
  studentId: string;
  body: string;
  createdAt: string;
}

interface AssignmentItem {
  id: string;
  studentId: string;
  type: string;
  instructions: string;
  status: string;
  createdAt: string;
}

export default function CoachWorkspace() {
  const [students, setStudents] = useState<StudentItem[]>([]);
  const [notes, setNotes] = useState<NoteItem[]>([]);
  const [assignments, setAssignments] = useState<AssignmentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState('');

  // Roster & student management
  const [studentIdentifier, setStudentIdentifier] = useState('');
  const [addingStudent, setAddingStudent] = useState(false);
  const [selectedStudentId, setSelectedStudentId] = useState<string>('');

  // Notes & Assignments
  const [noteText, setNoteText] = useState('');
  const [savingNote, setSavingNote] = useState(false);
  const [assignText, setAssignText] = useState('');
  const [assignType, setAssignType] = useState('puzzle');
  const [savingAssign, setSavingAssign] = useState(false);

  // Live Classroom interactive state
  const [orientation, setOrientation] = useState<'white' | 'black'>('white');
  const [boardResetKey, setBoardResetKey] = useState(0);
  const [arrows, setArrows] = useState<BoardArrow[]>([]);
  const [highlights, setHighlights] = useState<string[]>([]);
  const [chatMessages, setChatMessages] = useState<Array<{ sender: string; text: string }>>([]);
  const [chatInput, setChatInput] = useState('');

  const loadCoachData = useCallback(async () => {
    setError('');
    try {
      const res = await fetch('/api/coach', { cache: 'no-store' });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Failed to load coach workspace');
      setStudents(data.students || []);
      setNotes(data.notes || []);
      setAssignments(data.assignments || []);
      if (!selectedStudentId && data.students?.length > 0) {
        setSelectedStudentId(data.students[0].id);
      }
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to load coach data');
    } finally {
      setLoading(false);
    }
  }, [selectedStudentId]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadCoachData();
    }, 0);
    return () => clearTimeout(timer);
  }, [loadCoachData]);

  const handleAddStudent = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!studentIdentifier.trim()) return;
    setAddingStudent(true);
    setError('');
    setFeedback('');
    try {
      const res = await fetch('/api/coach', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'add_student', identifier: studentIdentifier.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Could not add student');
      setStudentIdentifier('');
      setFeedback(data.message || 'Student added');
      await loadCoachData();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Could not add student');
    } finally {
      setAddingStudent(false);
    }
  };

  const handleSaveNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStudentId || !noteText.trim()) return;
    setSavingNote(true);
    setError('');
    setFeedback('');
    try {
      const res = await fetch('/api/coach', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'save_note', studentId: selectedStudentId, body: noteText.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Could not save note');
      setNoteText('');
      setFeedback('Private note saved.');
      await loadCoachData();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to save note');
    } finally {
      setSavingNote(false);
    }
  };

  const handleAssignTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStudentId || !assignText.trim()) return;
    setSavingAssign(true);
    setError('');
    setFeedback('');
    try {
      const res = await fetch('/api/coach', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'assign',
          studentId: selectedStudentId,
          type: assignType,
          instructions: assignText.trim(),
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Could not create assignment');
      setAssignText('');
      setFeedback('Assignment sent to student.');
      await loadCoachData();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Failed to create assignment');
    } finally {
      setSavingAssign(false);
    }
  };

  const selectedStudent = students.find((s) => s.id === selectedStudentId) || null;
  const studentNotes = notes.filter((n) => n.studentId === selectedStudentId);
  const studentAssignments = assignments.filter((a) => a.studentId === selectedStudentId);

  return (
    <div className="py-8 px-4 sm:px-8 max-w-7xl mx-auto space-y-6 flex flex-col">
      <div className="flex flex-col md:flex-row justify-between md:items-end gap-4 bg-primary/5 p-6 sm:p-8 rounded-2xl border border-primary/20">
        <div>
          <div className="inline-flex items-center px-3 py-1 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 text-xs font-semibold mb-3">
            <Users className="w-3.5 h-3.5 mr-2" />
            {students.length} {students.length === 1 ? 'Student' : 'Students'} on Roster
          </div>
          <h1 className="text-3xl font-bold">Coach Dashboard</h1>
          <p className="text-muted-foreground mt-1">
            Manage students, assign training plans, run live board reviews, and record private observations.
          </p>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-destructive/10 border border-destructive/30 text-destructive text-sm font-medium">
          {error}
        </div>
      )}
      {feedback && (
        <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-sm font-medium">
          {feedback}
        </div>
      )}

      <Tabs defaultValue="roster" className="flex-1 flex flex-col">
        <TabsList className="w-fit">
          <TabsTrigger value="roster">Student Roster</TabsTrigger>
          <TabsTrigger value="classroom">Live Classroom</TabsTrigger>
          <TabsTrigger value="notes">Private Notes &amp; Assignments</TabsTrigger>
        </TabsList>

        <TabsContent value="roster" className="mt-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>My Students</CardTitle>
                <CardDescription>Add registered ChessNova players by email or username.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                <form onSubmit={handleAddStudent} className="flex flex-col sm:flex-row gap-2">
                  <Input
                    placeholder="Student email or username..."
                    value={studentIdentifier}
                    onChange={(e) => setStudentIdentifier(e.target.value)}
                    disabled={addingStudent}
                  />
                  <Button type="submit" disabled={addingStudent || !studentIdentifier.trim()}>
                    {addingStudent ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : <Plus className="w-4 h-4 mr-2" />}
                    Add Student
                  </Button>
                </form>

                {loading ? (
                  <div className="py-8 text-center text-muted-foreground text-sm">Loading roster...</div>
                ) : students.length === 0 ? (
                  <div className="py-8 text-center text-muted-foreground text-sm">
                    No students linked yet. Enter a player&apos;s email or username above to add them.
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse">
                      <thead>
                        <tr className="border-b text-sm text-muted-foreground">
                          <th className="pb-3 font-medium">Student</th>
                          <th className="pb-3 font-medium">Rating</th>
                          <th className="pb-3 font-medium">Games</th>
                          <th className="pb-3 font-medium">Status</th>
                          <th className="pb-3 font-medium text-right">Select</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {students.map((student) => (
                          <tr key={student.id} className="hover:bg-muted/30">
                            <td className="py-3.5 font-medium">
                              <div className="flex items-center gap-3">
                                <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center font-bold text-xs uppercase">
                                  {student.name.slice(0, 2)}
                                </div>
                                <div>
                                  <div className="text-sm">{student.name}</div>
                                  <div className="text-xs text-muted-foreground">{student.email}</div>
                                </div>
                              </div>
                            </td>
                            <td className="py-3.5 font-mono text-sm">{student.rating}</td>
                            <td className="py-3.5 text-sm">{student.gamesCount}</td>
                            <td className="py-3.5">
                              <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 capitalize">
                                {student.status}
                              </span>
                            </td>
                            <td className="py-3.5 text-right">
                              <Button
                                variant={selectedStudentId === student.id ? 'default' : 'ghost'}
                                size="sm"
                                onClick={() => setSelectedStudentId(student.id)}
                              >
                                {selectedStudentId === student.id ? 'Selected' : 'Inspect'}
                              </Button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center text-base">
                  <Calendar className="w-4 h-4 mr-2 text-primary" />
                  Selected Student Summary
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                {selectedStudent ? (
                  <>
                    <div className="p-4 rounded-xl bg-muted/40 border space-y-1">
                      <div className="font-bold text-base">{selectedStudent.name}</div>
                      <div className="text-xs text-muted-foreground">{selectedStudent.email}</div>
                      <div className="pt-2 flex gap-4 text-xs">
                        <span>Rating: <strong>{selectedStudent.rating}</strong></span>
                        <span>Games: <strong>{selectedStudent.gamesCount}</strong></span>
                      </div>
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {studentAssignments.length} active assignment(s) • {studentNotes.length} private note(s)
                    </div>
                  </>
                ) : (
                  <p className="text-muted-foreground text-sm">
                    Select or add a student to view their details, notes, and assignments.
                  </p>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="classroom" className="mt-6 flex flex-col lg:flex-row gap-6">
          <Card className="flex-1 flex flex-col items-center justify-center bg-card/50 p-4">
            <div className="w-full max-w-[540px]">
              <InteractiveChessboard
                initialFen="start"
                orientation={orientation}
                arrows={arrows}
                highlights={highlights}
                resetKey={boardResetKey}
                readonly={false}
              />
            </div>
          </Card>

          <Card className="w-full lg:w-80 shrink-0 p-4 space-y-4">
            <h3 className="font-bold border-b pb-2">Board Controls</h3>
            <div className="grid grid-cols-2 gap-2">
              <Button
                variant="outline"
                size="sm"
                className="justify-start"
                onClick={() => setOrientation((o) => (o === 'white' ? 'black' : 'white'))}
              >
                <FlipVertical className="w-4 h-4 mr-2" /> Flip Board
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="justify-start"
                onClick={() => {
                  setArrows([{ from: 'e2', to: 'e4', color: 'rgba(16, 185, 129, 0.85)' }]);
                  setHighlights(['d5', 'f7']);
                }}
              >
                <Navigation className="w-4 h-4 mr-2" /> Demo Arrow
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="justify-start"
                onClick={() => {
                  setArrows([]);
                  setHighlights([]);
                }}
              >
                Clear Marks
              </Button>
              <Button
                variant="outline"
                size="sm"
                className="justify-start"
                onClick={() => setBoardResetKey((k) => k + 1)}
              >
                <RotateCcw className="w-4 h-4 mr-2" /> Reset Board
              </Button>
            </div>

            <div className="border-t pt-4">
              <h3 className="font-bold mb-2 text-sm">Session Scratchpad</h3>
              <div className="h-40 bg-muted/50 rounded-md p-2.5 text-xs overflow-y-auto mb-2 space-y-1.5">
                {chatMessages.length === 0 ? (
                  <p className="text-muted-foreground">Log live session talking points here...</p>
                ) : (
                  chatMessages.map((m, i) => (
                    <p key={i}>
                      <span className="font-semibold text-primary">{m.sender}:</span> {m.text}
                    </p>
                  ))
                )}
              </div>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (!chatInput.trim()) return;
                  setChatMessages((prev) => [...prev, { sender: 'Coach', text: chatInput.trim() }]);
                  setChatInput('');
                }}
                className="flex gap-2"
              >
                <Input
                  placeholder="Add note to session..."
                  className="h-8 text-xs"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                />
                <Button type="submit" size="sm" className="h-8 px-2.5">
                  <Send className="w-3.5 h-3.5" />
                </Button>
              </form>
            </div>
          </Card>
        </TabsContent>

        <TabsContent value="notes" className="mt-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Private Coach Notes</CardTitle>
                <CardDescription>Saved securely to Supabase and never visible to the student.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <form onSubmit={handleSaveNote} className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="text-sm font-medium">Select Student</label>
                    <select
                      value={selectedStudentId}
                      onChange={(e) => setSelectedStudentId(e.target.value)}
                      className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                    >
                      {students.length === 0 && <option value="">No students on roster</option>}
                      {students.map((s) => (
                        <option key={s.id} value={s.id}>{s.name}</option>
                      ))}
                    </select>
                  </div>
                  <Textarea
                    placeholder="Add private observations about playstyle, blindspots, and calculation habits..."
                    className="min-h-[120px]"
                    value={noteText}
                    onChange={(e) => setNoteText(e.target.value)}
                    disabled={!selectedStudentId || savingNote}
                  />
                  <Button type="submit" disabled={!selectedStudentId || !noteText.trim() || savingNote}>
                    {savingNote && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                    Save Note
                  </Button>
                </form>

                {studentNotes.length > 0 && (
                  <div className="pt-4 border-t space-y-2">
                    <div className="text-xs font-semibold uppercase text-muted-foreground">Saved Notes</div>
                    {studentNotes.map((n) => (
                      <div key={n.id} className="p-3 rounded-lg bg-muted/40 border text-sm">
                        {n.body}
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Assign Training Task</CardTitle>
                <CardDescription>Assign puzzles, game reviews, or opening drills.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <form onSubmit={handleAssignTask} className="space-y-4">
                  <div className="space-y-1.5">
                    <label className="text-sm font-medium">Task Type</label>
                    <select
                      value={assignType}
                      onChange={(e) => setAssignType(e.target.value)}
                      className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
                    >
                      <option value="puzzle">SM-2 Tactical Drills</option>
                      <option value="game">Game Analysis Review</option>
                      <option value="lesson">Opening / Endgame Lesson</option>
                    </select>
                  </div>
                  <Textarea
                    placeholder="e.g., Complete 10 Shadow Replay drills on back-rank tactics before Friday..."
                    className="min-h-[120px]"
                    value={assignText}
                    onChange={(e) => setAssignText(e.target.value)}
                    disabled={!selectedStudentId || savingAssign}
                  />
                  <Button type="submit" disabled={!selectedStudentId || !assignText.trim() || savingAssign}>
                    {savingAssign && <Loader2 className="w-4 h-4 mr-2 animate-spin" />}
                    Assign Homework
                  </Button>
                </form>

                {studentAssignments.length > 0 && (
                  <div className="pt-4 border-t space-y-2">
                    <div className="text-xs font-semibold uppercase text-muted-foreground">Assigned Tasks</div>
                    {studentAssignments.map((a) => (
                      <div key={a.id} className="p-3 rounded-lg bg-muted/40 border text-sm flex justify-between gap-2">
                        <span>{a.instructions}</span>
                        <span className="text-xs uppercase px-2 py-0.5 rounded bg-primary/10 text-primary h-fit">
                          {a.type}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}

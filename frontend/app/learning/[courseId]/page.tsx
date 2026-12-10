'use client';

import { useState, useEffect, useCallback } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import ReactMarkdown from 'react-markdown';
import { ArrowLeft, CheckCircle2, Loader2 } from 'lucide-react';
import InteractiveChessboard from '@/components/InteractiveChessboard';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';

interface LessonSummary {
  id: string;
  title: string;
  order: number;
  is_generative?: boolean;
}

interface CourseDetail {
  id: string;
  title: string;
  description: string;
  category: string;
  difficulty: number;
  lessons: LessonSummary[];
}

interface LessonDetail {
  id: string;
  title: string;
  content: string;
  fen_position?: string | null;
  progress?: { completed: boolean; score: number };
}

export default function CoursePage() {
  const params = useParams<{ courseId: string }>();
  const [course, setCourse] = useState<CourseDetail | null>(null);
  const [activeLesson, setActiveLesson] = useState<LessonDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [completing, setCompleting] = useState(false);

  const loadLesson = useCallback(async (lessonId: string) => {
    try {
      const res = await fetch(`/api/backend/api/learning/lessons/${lessonId}`, {
        cache: 'no-store',
      });
      if (res.ok) {
        const data: LessonDetail = await res.json();
        setActiveLesson(data);
      }
    } catch (err) {
      console.error(err);
    }
  }, []);

  useEffect(() => {
    if (!params?.courseId) return;
    const fetchCourse = async () => {
      try {
        const res = await fetch(`/api/backend/api/learning/courses/${params.courseId}`, {
          cache: 'no-store',
        });
        if (res.ok) {
          const data: CourseDetail = await res.json();
          setCourse(data);
          if (data.lessons && data.lessons.length > 0) {
            await loadLesson(data.lessons[0].id);
          }
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    void fetchCourse();
  }, [params?.courseId, loadLesson]);

  const markComplete = async () => {
    if (!activeLesson || completing) return;
    setCompleting(true);
    try {
      const res = await fetch(`/api/backend/api/learning/lessons/${activeLesson.id}/complete`, {
        method: 'POST',
      });
      if (res.ok) {
        await loadLesson(activeLesson.id);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setCompleting(false);
    }
  };

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center text-muted-foreground">
        <Loader2 className="w-5 h-5 mr-2 animate-spin" />
        Loading course...
      </div>
    );
  }

  if (!course) {
    return (
      <div className="p-8 text-center space-y-4">
        <p className="text-muted-foreground">Course not found.</p>
        <Link href="/learning" className="text-primary hover:underline text-sm font-medium">
          ← Back to Learning Center
        </Link>
      </div>
    );
  }

  return (
    <div className="py-8 px-4 sm:px-8 max-w-7xl mx-auto space-y-6">
      <Link href="/learning" className="inline-flex items-center text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft className="w-4 h-4 mr-1.5" />
        Back to Learning Center
      </Link>

      <div className="flex flex-col md:flex-row gap-6">
        <Card className="w-full md:w-72 shrink-0 h-fit">
          <CardHeader>
            <CardTitle className="text-lg">{course.title}</CardTitle>
            <p className="text-xs text-muted-foreground">{course.description}</p>
          </CardHeader>
          <CardContent className="space-y-1.5">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground pb-2 border-b">
              Lessons
            </h3>
            {course.lessons?.map((lesson) => (
              <button
                key={lesson.id}
                onClick={() => loadLesson(lesson.id)}
                className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                  activeLesson?.id === lesson.id
                    ? 'bg-primary text-primary-foreground font-semibold'
                    : 'hover:bg-accent text-muted-foreground hover:text-foreground'
                }`}
              >
                {lesson.order + 1}. {lesson.title}
              </button>
            ))}
          </CardContent>
        </Card>

        <Card className="flex-1">
          {activeLesson ? (
            <>
              <CardHeader className="flex flex-row items-center justify-between border-b">
                <CardTitle className="text-xl">{activeLesson.title}</CardTitle>
                {activeLesson.progress?.completed ? (
                  <span className="inline-flex items-center gap-1.5 bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 px-3 py-1 rounded-full text-xs font-semibold">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Completed
                  </span>
                ) : (
                  <Button onClick={markComplete} size="sm" disabled={completing}>
                    {completing && <Loader2 className="w-3.5 h-3.5 mr-1.5 animate-spin" />}
                    Mark as Complete
                  </Button>
                )}
              </CardHeader>
              <CardContent className="p-6 flex flex-col lg:flex-row gap-8">
                {activeLesson.fen_position && (
                  <div className="w-full lg:w-1/2 max-w-[460px]">
                    <InteractiveChessboard initialFen={activeLesson.fen_position} readonly={false} />
                  </div>
                )}
                <div className={`w-full ${activeLesson.fen_position ? 'lg:w-1/2' : ''} prose dark:prose-invert max-w-none text-sm leading-relaxed`}>
                  <ReactMarkdown>{activeLesson.content}</ReactMarkdown>
                </div>
              </CardContent>
            </>
          ) : (
            <CardContent className="p-8 text-center text-muted-foreground">
              Select a lesson to begin.
            </CardContent>
          )}
        </Card>
      </div>
    </div>
  );
}

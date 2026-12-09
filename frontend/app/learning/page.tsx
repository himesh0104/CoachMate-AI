'use client';

import { useEffect, useState } from 'react';
import Link from 'next/link';

interface CourseItem {
  id: string;
  title: string;
  category: string;
  description: string;
}

export default function LearningPage() {
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/backend/api/learning/courses', { cache: 'no-store' })
      .then((res) => (res.ok ? res.json() : []))
      .then((data) => setCourses(Array.isArray(data) ? data : []))
      .catch(() => setCourses([]))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="p-8 text-center text-muted-foreground">Loading courses...</div>;

  return (
    <div className="py-8 px-8 max-w-7xl mx-auto space-y-8">
      <div className="flex justify-between items-center bg-card p-6 rounded-2xl shadow-sm border">
        <h1 className="text-2xl font-bold">Learning Center</h1>
        <Link href="/coach-ai" className="text-sm font-medium text-primary hover:underline">
          Practice with Socratic Coach →
        </Link>
      </div>

      <div className="bg-card p-8 rounded-2xl shadow-sm border">
        {courses.length === 0 ? (
          <div className="text-center py-12 text-muted-foreground">
            No structured courses seeded yet—use your Socratic Coach or Shadow Replay drills to train directly from your games!
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {courses.map((course) => (
              <div key={course.id} className="border rounded-2xl p-6 flex flex-col justify-between bg-muted/20">
                <div>
                  <div className="flex justify-between items-start mb-3">
                    <h4 className="font-bold text-lg">{course.title}</h4>
                    <span className="text-xs font-semibold bg-primary/10 text-primary px-3 py-1 rounded-full capitalize">
                      {course.category}
                    </span>
                  </div>
                  <p className="text-muted-foreground text-sm mb-6">{course.description}</p>
                </div>
                <Link href={`/learning/${course.id}`} className="text-sm font-bold text-primary hover:underline">
                  Start Course →
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

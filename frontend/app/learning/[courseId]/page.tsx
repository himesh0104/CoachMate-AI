'use client';

import { useState, useEffect } from 'react';
import { useRouter, useParams } from 'next/navigation';
import InteractiveChessboard from '@/components/InteractiveChessboard';

export default function CoursePage() {
  const params = useParams<{ courseId: string }>();
  const [course, setCourse] = useState<any>(null);
  const [activeLesson, setActiveLesson] = useState<any>(null);
  const [lessonContent, setLessonContent] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    if (!params?.courseId) return;
    const fetchCourse = async () => {
      try {
        const token = localStorage.getItem('token');
        if (!token) {
          router.push('/login');
          return;
        }

        const res = await fetch(`http://localhost:8000/api/learning/courses/${params.courseId}`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });

        if (res.ok) {
          const data = await res.json();
          setCourse(data);
          if (data.lessons && data.lessons.length > 0) {
            loadLesson(data.lessons[0].id, token);
          }
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    };

    fetchCourse();
  }, [params.courseId, router]);

  const loadLesson = async (lessonId: string, token: string | null = null) => {
    if (!token) token = localStorage.getItem('token');
    if (!token) return;

    try {
      const res = await fetch(`http://localhost:8000/api/learning/lessons/${lessonId}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (res.ok) {
        const data = await res.json();
        setLessonContent(data);
        setActiveLesson(data);
      }
    } catch (err) {
      console.error(err);
    }
  };

  const markComplete = async () => {
    const token = localStorage.getItem('token');
    if (!token || !activeLesson) return;

    try {
      await fetch(`http://localhost:8000/api/learning/lessons/${activeLesson.id}/complete`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      // reload lesson to update progress
      loadLesson(activeLesson.id, token);
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) return <div className="p-8 text-center">Loading course...</div>;
  if (!course) return <div className="p-8 text-center">Course not found</div>;

  return (
    <div className="min-h-screen bg-gray-50 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row gap-8">
        
        {/* Sidebar */}
        <div className="w-full md:w-1/4 space-y-6">
          <div className="bg-white p-6 rounded-lg shadow">
            <h2 className="text-xl font-bold mb-2">{course.title}</h2>
            <p className="text-sm text-gray-600 mb-4">{course.description}</p>
            
            <h3 className="font-semibold border-b pb-2 mb-2">Lessons</h3>
            <ul className="space-y-2">
              {course.lessons?.map((lesson: any) => (
                <li key={lesson.id}>
                  <button 
                    onClick={() => loadLesson(lesson.id)}
                    className={`w-full text-left px-3 py-2 rounded text-sm ${activeLesson?.id === lesson.id ? 'bg-blue-100 font-bold' : 'hover:bg-gray-100'}`}
                  >
                    {lesson.order + 1}. {lesson.title}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Main Content */}
        <div className="flex-1">
          {lessonContent ? (
            <div className="bg-white p-6 rounded-lg shadow space-y-6">
              <div className="flex justify-between items-center border-b pb-4">
                <h2 className="text-2xl font-bold">{lessonContent.title}</h2>
                {lessonContent.progress?.completed ? (
                  <span className="bg-green-100 text-green-800 px-3 py-1 rounded-full text-sm font-semibold">Completed</span>
                ) : (
                  <button onClick={markComplete} className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 text-sm font-semibold">
                    Mark as Complete
                  </button>
                )}
              </div>
              
              <div className="flex flex-col lg:flex-row gap-8">
                {lessonContent.fen_position && (
                  <div className="w-full lg:w-1/2">
                    <InteractiveChessboard initialFen={lessonContent.fen_position} readonly={false} />
                  </div>
                )}
                
                <div className={`w-full ${lessonContent.fen_position ? 'lg:w-1/2' : ''} prose max-w-none`}>
                  {/* Real app would use react-markdown here */}
                  <div dangerouslySetInnerHTML={{ __html: lessonContent.content.replace(/\n/g, '<br/>') }} />
                </div>
              </div>
            </div>
          ) : (
            <div className="bg-white p-6 rounded-lg shadow text-center text-gray-500">
              Select a lesson to begin.
            </div>
          )}
        </div>

      </div>
    </div>
  );
}

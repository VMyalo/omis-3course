/** Общие типы данных, получаемые от API. */

export type Role = "student" | "teacher" | "admin";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  xp: number;
  group?: string | null;
}

export interface RegisterPayload {
  email: string;
  full_name: string;
  password: string;
  role: "student" | "teacher";
  group?: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface LeaderboardEntry {
  /** Optional: the backend returns users sorted by XP; the UI derives the rank. */
  rank?: number;
  id: number;
  full_name: string;
  xp: number;
  role: Role;
}

export interface Lesson {
  id: number;
  module_id?: number;
  title: string;
  content: string;
  content_type?: string;
  duration_minutes?: number;
  position?: number;
  interaction_prompt?: string | null;
  interaction_options?: string[] | null;
  interaction_correct?: string | null;
}

export interface Module {
  id: number;
  course_id?: number;
  title: string;
  position?: number;
  lessons?: Lesson[];
}

export interface Course {
  id: number;
  title: string;
  description: string;
  category?: string | null;
  teacher_id: number;
  teacher_name?: string | null;
  created_at?: string;
  modules?: Module[];
}

export interface CoursePayload {
  title: string;
  description: string;
  category?: string;
}

export interface ModulePayload {
  title: string;
  position?: number;
}

export interface LessonPayload {
  title: string;
  content: string;
  content_type?: string;
  duration_minutes?: number;
  position?: number;
  interaction_prompt?: string;
  interaction_options?: string[];
  interaction_correct?: string;
}

export interface LessonResult {
  xp_earned: number;
  correct: boolean | null;
  progress_pct: number;
}

export type QuestionType = "single_choice" | "text" | "matching";

export type CorrectAnswer = string | string[] | Record<string, string>;

export interface Question {
  id: number;
  type: QuestionType;
  prompt: string;
  options?: string[] | null;
  correct_answer?: CorrectAnswer | null;
  points?: number;
  topic?: string | null;
}

export interface QuestionPayload {
  type: QuestionType;
  prompt: string;
  options?: string[];
  correct_answer: CorrectAnswer;
  points?: number;
  topic?: string;
}

export interface Test {
  id: number;
  course_id: number;
  title: string;
  topic: string;
  passing_score?: number;
  questions: Question[];
}

export interface TestPayload {
  title: string;
  topic: string;
  passing_score?: number;
  questions: QuestionPayload[];
}

export interface TestResult {
  score: number;
  max_score: number;
  passed: boolean;
  earned_xp: number;
  per_question: Array<{
    question_id: number;
    prompt: string;
    earned: number;
    max: number;
    correct: boolean;
  }>;
}

export interface Assignment {
  id: number;
  course_id: number;
  title: string;
  description: string;
  deadline: string;
  max_score?: number;
  created_at?: string;
}

export interface AssignmentPayload {
  title: string;
  description: string;
  deadline: string;
  max_score?: number;
}

export interface Submission {
  id: number;
  assignment_id: number;
  student_id: number;
  student_name?: string | null;
  content: string;
  submitted_at: string;
  score: number | null;
  feedback: string | null;
  graded_at: string | null;
  is_late: boolean;
}

export interface Post {
  id: number;
  thread_id: number;
  author_id: number;
  author_name?: string | null;
  content: string;
  created_at: string;
  is_accepted: boolean;
}

export interface Thread {
  id: number;
  course_id: number;
  title: string;
  author_id: number;
  author_name?: string | null;
  created_at: string;
  solved: boolean;
  posts: Post[];
}

export interface ThreadPayload {
  title: string;
  content: string;
  lesson_id?: number;
}

export interface ChatMessage {
  id: number;
  course_id: number;
  author_id: number;
  author_name?: string | null;
  content: string;
  created_at: string;
}

export interface Badge {
  id: number;
  code: string;
  name: string;
  description: string;
  icon: string;
}

export interface Gamification {
  xp: number;
  rank: number;
  badges: Badge[];
}

export interface AnalyticsData {
  course_id: number | null;
  group?: string | null;
  students_count: number;
  average_grade: number;
  assignment_completion_pct: number;
  course_completion_pct: number;
  engagement_minutes: number;
  discussion_activity: number;
  error_topics: Array<{ topic: string; count: number }>;
  suggestion: string | null;
}

export interface Notification {
  id: number;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
}

export interface Enrollment {
  id: number;
  user_id: number;
  course_id: number;
  enrolled_at: string;
}

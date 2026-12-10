import type {
  AnalyticsData,
  Assignment,
  AssignmentPayload,
  Badge,
  ChatMessage,
  Course,
  CoursePayload,
  Enrollment,
  Gamification,
  LeaderboardEntry,
  Lesson,
  LessonPayload,
  LessonResult,
  LoginResponse,
  Module,
  ModulePayload,
  Notification,
  Post,
  RegisterPayload,
  Submission,
  Test,
  TestPayload,
  TestResult,
  Thread,
  ThreadPayload,
  User,
} from "../types";
import { getErrorMessage, isRecord } from "../utils";

const BASE_URL: string = import.meta.env.VITE_API_URL ?? "/api/v1";
const TOKEN_KEY = "omis_token";

export const tokenStore = {
  get(): string | null {
    return localStorage.getItem(TOKEN_KEY);
  },
  set(token: string): void {
    localStorage.setItem(TOKEN_KEY, token);
  },
  clear(): void {
    localStorage.removeItem(TOKEN_KEY);
  },
};

export class ApiError extends Error {
  readonly status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function parseApiError(payload: unknown, status: number): string {
  if (!isRecord(payload)) return `Ошибка сервера (${status})`;
  const detail = payload.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item: unknown) => {
        if (!isRecord(item)) return "";
        const msg = typeof item.msg === "string" ? item.msg : "Некорректное значение";
        const loc = Array.isArray(item.loc)
          ? item.loc.filter((part: unknown) => typeof part === "string").join(".")
          : "";
        return loc ? `${loc}: ${msg}` : msg;
      })
      .filter(Boolean);
    if (parts.length > 0) return parts.join("; ");
  }
  if (typeof payload.message === "string") return payload.message;
  return `Ошибка сервера (${status})`;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = tokenStore.get();
  const headers: Record<string, string> = {
    ...(init.headers as Record<string, string> | undefined),
  };

  const hasBody = init.body !== undefined && init.body !== null;
  if (
    hasBody &&
    !(init.body instanceof FormData) &&
    !(init.body instanceof URLSearchParams) &&
    !headers["Content-Type"]
  ) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError("Не удалось связаться с сервером. Проверьте подключение.", 0);
  }

  if (!response.ok) {
    let payload: unknown = null;
    try {
      payload = await response.json();
    } catch {
      // Ответ без JSON — используем стандартное сообщение.
    }
    throw new ApiError(parseApiError(payload, response.status), response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  if (contentType.includes("application/json")) {
    return (await response.json()) as T;
  }
  return (await response.text()) as T;
}

function jsonBody(body: unknown): Pick<RequestInit, "body" | "headers"> {
  return {
    body: JSON.stringify(body),
    headers: { "Content-Type": "application/json" },
  };
}

async function downloadFile(path: string, fallbackName: string): Promise<void> {
  const token = tokenStore.get();
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, { headers });
  } catch {
    throw new ApiError("Не удалось скачать файл", 0);
  }
  if (!response.ok) {
    throw new ApiError(`Не удалось скачать файл (${response.status})`, response.status);
  }

  const blob = await response.blob();
  const disposition = response.headers.get("content-disposition") ?? "";
  const match = /filename="?([^";]+)"?/i.exec(disposition);
  const filename = match?.[1] ?? fallbackName;
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  auth: {
    login(username: string, password: string): Promise<LoginResponse> {
      return request<LoginResponse>("/auth/login", {
        method: "POST",
        body: new URLSearchParams({ username, password }),
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
      });
    },
    register(payload: RegisterPayload): Promise<User> {
      return request<User>("/auth/register", { method: "POST", ...jsonBody(payload) });
    },
    me(): Promise<User> {
      return request<User>("/auth/me");
    },
  },

  users: {
    leaderboard(): Promise<LeaderboardEntry[]> {
      return request<LeaderboardEntry[]>("/users/leaderboard");
    },
    get(id: number): Promise<User> {
      return request<User>(`/users/${id}`);
    },
  },

  courses: {
    list(): Promise<Course[]> {
      return request<Course[]>("/courses");
    },
    get(id: number): Promise<Course> {
      return request<Course>(`/courses/${id}`);
    },
    create(payload: CoursePayload): Promise<Course> {
      return request<Course>("/courses", { method: "POST", ...jsonBody(payload) });
    },
    enroll(id: number): Promise<Enrollment> {
      return request<Enrollment>(`/courses/${id}/enroll`, { method: "POST" });
    },
    enrolled(): Promise<Course[]> {
      return request<Course[]>("/courses/me/enrolled");
    },
    addModule(courseId: number, payload: ModulePayload): Promise<Module> {
      return request<Module>(`/courses/${courseId}/modules`, {
        method: "POST",
        ...jsonBody(payload),
      });
    },
    addLesson(moduleId: number, payload: LessonPayload): Promise<Lesson> {
      return request<Lesson>(`/modules/${moduleId}/lessons`, {
        method: "POST",
        ...jsonBody(payload),
      });
    },
    updateModule(moduleId: number, payload: Partial<ModulePayload>): Promise<Module> {
      return request<Module>(`/modules/${moduleId}`, { method: "PATCH", ...jsonBody(payload) });
    },
    deleteModule(moduleId: number): Promise<void> {
      return request<void>(`/modules/${moduleId}`, { method: "DELETE" });
    },
    updateLesson(lessonId: number, payload: Partial<LessonPayload>): Promise<Lesson> {
      return request<Lesson>(`/lessons/${lessonId}`, { method: "PATCH", ...jsonBody(payload) });
    },
    deleteLesson(lessonId: number): Promise<void> {
      return request<void>(`/lessons/${lessonId}`, { method: "DELETE" });
    },
    updateCourse(courseId: number, payload: Partial<CoursePayload>): Promise<Course> {
      return request<Course>(`/courses/${courseId}`, { method: "PATCH", ...jsonBody(payload) });
    },
    deleteCourse(courseId: number): Promise<void> {
      return request<void>(`/courses/${courseId}`, { method: "DELETE" });
    },
    lessons(courseId: number): Promise<Lesson[]> {
      return request<Lesson[]>(`/courses/${courseId}/lessons`);
    },
    addTest(courseId: number, payload: TestPayload): Promise<Test> {
      return request<Test>(`/courses/${courseId}/tests`, {
        method: "POST",
        ...jsonBody(payload),
      });
    },
    tests(courseId: number): Promise<Test[]> {
      return request<Test[]>(`/courses/${courseId}/tests`);
    },
    addAssignment(courseId: number, payload: AssignmentPayload): Promise<Assignment> {
      return request<Assignment>(`/courses/${courseId}/assignments`, {
        method: "POST",
        ...jsonBody(payload),
      });
    },
    assignments(courseId: number): Promise<Assignment[]> {
      return request<Assignment[]>(`/courses/${courseId}/assignments`);
    },
    createThread(courseId: number, payload: ThreadPayload): Promise<Thread> {
      return request<Thread>(`/courses/${courseId}/threads`, {
        method: "POST",
        ...jsonBody(payload),
      });
    },
    threads(courseId: number): Promise<Thread[]> {
      return request<Thread[]>(`/courses/${courseId}/threads`);
    },
    sendChatMessage(courseId: number, content: string): Promise<ChatMessage> {
      return request<ChatMessage>(`/courses/${courseId}/chat`, {
        method: "POST",
        ...jsonBody({ content }),
      });
    },
    chat(courseId: number, limit = 50): Promise<ChatMessage[]> {
      return request<ChatMessage[]>(`/courses/${courseId}/chat?limit=${limit}`);
    },
  },

  lessons: {
    complete(id: number, choiceAnswer: string | null, secondsSpent: number): Promise<LessonResult> {
      return request<LessonResult>(`/lessons/${id}/complete`, {
        method: "POST",
        ...jsonBody({ choice_answer: choiceAnswer, seconds_spent: secondsSpent }),
      });
    },
  },

  tests: {
    get(id: number): Promise<Test> {
      return request<Test>(`/tests/${id}`);
    },
    submit(id: number, answers: Record<string, unknown>): Promise<TestResult> {
      return request<TestResult>(`/tests/${id}/submit`, {
        method: "POST",
        ...jsonBody({ answers }),
      });
    },
    delete(id: number): Promise<void> {
      return request<void>(`/tests/${id}`, { method: "DELETE" });
    },
  },

  assignments: {
    submit(id: number, content: string): Promise<Submission> {
      return request<Submission>(`/assignments/${id}/submit`, {
        method: "POST",
        ...jsonBody({ content }),
      });
    },
    submissions(id: number): Promise<Submission[]> {
      return request<Submission[]>(`/assignments/${id}/submissions`);
    },
    mine(): Promise<Submission[]> {
      return request<Submission[]>("/assignments/mine");
    },
    notifyOverdue(): Promise<{ notified: number }> {
      return request<{ notified: number }>("/assignments/notify-overdue", { method: "POST" });
    },
  },

  submissions: {
    grade(id: number, score: number, feedback: string): Promise<Submission> {
      return request<Submission>(`/submissions/${id}/grade`, {
        method: "POST",
        ...jsonBody({ score, feedback }),
      });
    },
  },

  threads: {
    get(id: number): Promise<Thread> {
      return request<Thread>(`/threads/${id}`);
    },
    post(id: number, content: string): Promise<Post> {
      return request<Post>(`/threads/${id}/posts`, {
        method: "POST",
        ...jsonBody({ content }),
      });
    },
    accept(id: number, postId: number): Promise<Post> {
      return request<Post>(`/threads/${id}/accept`, {
        method: "POST",
        ...jsonBody({ post_id: postId }),
      });
    },
  },

  gamification: {
    me(): Promise<Gamification> {
      return request<Gamification>("/gamification/me");
    },
    badges(): Promise<Badge[]> {
      return request<Badge[]>("/gamification/badges");
    },
  },

  analytics: {
    course(id: number, periodDays: number): Promise<AnalyticsData> {
      return request<AnalyticsData>(`/analytics/courses/${id}?period_days=${periodDays}`);
    },
    group(group: string, periodDays: number): Promise<AnalyticsData> {
      return request<AnalyticsData>(
        `/analytics/groups/${encodeURIComponent(group)}?period_days=${periodDays}`,
      );
    },
    downloadCsv(id: number): Promise<void> {
      return downloadFile(`/analytics/courses/${id}/export.csv`, `course-${id}.csv`);
    },
    downloadPdf(id: number): Promise<void> {
      return downloadFile(`/analytics/courses/${id}/export.pdf`, `course-${id}.pdf`);
    },
  },

  notifications: {
    list(): Promise<Notification[]> {
      return request<Notification[]>("/notifications");
    },
    read(id: number): Promise<Notification> {
      return request<Notification>(`/notifications/${id}/read`, { method: "POST" });
    },
  },
};

export { getErrorMessage };

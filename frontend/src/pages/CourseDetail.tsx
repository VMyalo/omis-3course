import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import { AnalyticsView } from "../components/AnalyticsView";
import { AssignmentsTab } from "../components/course/AssignmentsTab";
import { ChatTab } from "../components/course/ChatTab";
import { ForumTab } from "../components/course/ForumTab";
import { LessonsTab } from "../components/course/LessonsTab";
import { TestsTab } from "../components/course/TestsTab";
import { Card, InlineMessage, PageHeader, Pill, StatusMessage, Tabs } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useRequest } from "../hooks/useRequest";
import type { AnalyticsData } from "../types";
import { getErrorMessage } from "../utils";

type TabKey = "lessons" | "tests" | "assignments" | "forum" | "chat" | "analytics";

const PERIODS = [7, 14, 30, 90];

export function CourseDetail() {
  const { id } = useParams<{ id: string }>();
  const [searchParams] = useSearchParams();
  const courseId = Number(id);
  const validId = Number.isFinite(courseId) && courseId > 0;
  const { user, can } = useAuth();
  const isTeacher = can(["teacher"]);

  const initialTab = searchParams.get("tab");
  const [tab, setTab] = useState<TabKey>(
    initialTab === "assignments" || initialTab === "tests" || initialTab === "forum" || initialTab === "chat"
      ? initialTab
      : "lessons",
  );
  const [period, setPeriod] = useState(30);
  const [downloadError, setDownloadError] = useState<string | null>(null);
  const [downloading, setDownloading] = useState(false);

  const course = useRequest(
    () => (validId ? api.courses.get(courseId) : Promise.reject(new Error("Некорректный идентификатор курса"))),
    [courseId, validId],
  );

  const analytics = useRequest<AnalyticsData | null>(
    () => (tab === "analytics" && validId ? api.analytics.course(courseId, period) : Promise.resolve(null)),
    [tab, courseId, period, validId],
  );

  // Перезагрузка курса не нужна при переключении вкладок: данные курса не меняются.

  const tabs: Array<{ key: TabKey; label: string }> = [
    { key: "lessons", label: "Уроки" },
    { key: "tests", label: "Тесты" },
    { key: "assignments", label: "Задания" },
    { key: "forum", label: "Обсуждения" },
    { key: "chat", label: "Чат" },
    ...(isTeacher ? [{ key: "analytics" as TabKey, label: "Аналитика" }] : []),
  ];

  const handleDownload = async (format: "csv" | "pdf") => {
    setDownloading(true);
    setDownloadError(null);
    try {
      if (format === "csv") await api.analytics.downloadCsv(courseId);
      else await api.analytics.downloadPdf(courseId);
    } catch (cause) {
      setDownloadError(getErrorMessage(cause));
    } finally {
      setDownloading(false);
    }
  };

  if (!validId) {
    return (
      <div className="page-stack">
        <StatusMessage error="Некорректный адрес курса" loading={false} />
      </div>
    );
  }

  return (
    <div className="page-stack">
      <Link to="/courses" className="text-link back-link">← Все курсы</Link>

      <PageHeader
        title={course.data?.title ?? "Курс"}
        subtitle={course.data?.description ?? "Загрузка курса..."}
        actions={
          course.data?.category ? (
            <Pill tone="info">{course.data.category}</Pill>
          ) : undefined
        }
      />

      <StatusMessage error={course.error} loading={course.loading} onRetry={course.reload} />

      {course.data && (
        <>
          <Card className="course-info-card">
            <div className="course-meta">
              <span>Модулей: <strong>{course.data.modules?.length ?? 0}</strong></span>
              <span>Уроков: <strong>{course.data.modules?.reduce((sum, module) => sum + (module.lessons?.length ?? 0), 0) ?? 0}</strong></span>
              <span>Преподаватель: <strong>{course.data.teacher_name ?? `#${course.data.teacher_id}`}</strong></span>
            </div>
          </Card>

          <Tabs items={tabs} active={tab} onChange={setTab} />

          <div style={{ display: tab === "lessons" ? "block" : "none" }}>
            <LessonsTab courseId={courseId} isTeacher={isTeacher} />
          </div>
          <div style={{ display: tab === "tests" ? "block" : "none" }}>
            <TestsTab courseId={courseId} isTeacher={isTeacher} />
          </div>
          <div style={{ display: tab === "assignments" ? "block" : "none" }}>
            <AssignmentsTab
              courseId={courseId}
              isTeacher={isTeacher}
              currentUserId={user?.id ?? null}
            />
          </div>
          <div style={{ display: tab === "forum" ? "block" : "none" }}>
            <ForumTab courseId={courseId} isTeacher={isTeacher} />
          </div>
          <div style={{ display: tab === "chat" ? "block" : "none" }}>
            <ChatTab courseId={courseId} currentUserId={user?.id ?? null} />
          </div>
          {isTeacher && (
            <div style={{ display: tab === "analytics" ? "block" : "none" }}>
              <div className="page-stack">
                <div className="filter-bar filter-bar-compact">
                  <label className="inline-select">
                    Период:
                    <select value={period} onChange={(event) => setPeriod(Number(event.target.value))}>
                      {PERIODS.map((days) => (
                        <option key={days} value={days}>{days} дней</option>
                      ))}
                    </select>
                  </label>
                </div>
                {downloadError && <InlineMessage kind="error">{downloadError}</InlineMessage>}
                <AnalyticsView
                  data={analytics.data}
                  loading={analytics.loading}
                  error={analytics.error}
                  onRetry={analytics.reload}
                  onDownloadCsv={() => void handleDownload("csv")}
                  onDownloadPdf={() => void handleDownload("pdf")}
                  downloading={downloading}
                />
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

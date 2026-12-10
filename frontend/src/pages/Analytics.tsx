import { useEffect, useState } from "react";
import { api } from "../api/client";
import { AnalyticsView } from "../components/AnalyticsView";
import { Card, Field, InlineMessage, PageHeader, StatusMessage } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useRequest } from "../hooks/useRequest";
import type { AnalyticsData } from "../types";
import { getErrorMessage } from "../utils";

type Mode = "course" | "group";

const PERIODS = [
  { value: "7", label: "7 дней" },
  { value: "14", label: "14 дней" },
  { value: "30", label: "30 дней" },
  { value: "90", label: "90 дней" },
];

export function Analytics() {
  const { user, can } = useAuth();
  const isAdmin = user?.role === "admin";
  const coursesRequest = useRequest(() => api.courses.list(), []);

  const [mode, setMode] = useState<Mode>("course");
  const [courseId, setCourseId] = useState("");
  const [group, setGroup] = useState(user?.group ?? "");
  const [period, setPeriod] = useState("30");
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState<string | null>(null);

  const courses = isAdmin
    ? coursesRequest.data ?? []
    : (coursesRequest.data ?? []).filter((course) => course.teacher_id === user?.id);

  useEffect(() => {
    if (mode === "course" && !courseId && courses.length > 0) {
      setCourseId(String(courses[0].id));
    }
  }, [courses, courseId, mode]);

  const analytics = useRequest<AnalyticsData | null>(() => {
    if (mode === "group") {
      if (!group.trim()) return Promise.resolve(null);
      return api.analytics.group(group.trim(), Number(period));
    }
    const id = Number(courseId);
    if (!courseId || !Number.isFinite(id)) return Promise.resolve(null);
    return api.analytics.course(id, Number(period));
  }, [mode, courseId, group, period]);

  const handleDownload = async (format: "csv" | "pdf") => {
    const id = Number(courseId);
    if (!courseId || !Number.isFinite(id)) return;
    setDownloading(true);
    setDownloadError(null);
    try {
      if (format === "csv") await api.analytics.downloadCsv(id);
      else await api.analytics.downloadPdf(id);
    } catch (cause) {
      setDownloadError(getErrorMessage(cause));
    } finally {
      setDownloading(false);
    }
  };

  const needsSelection =
    analytics.data === null && !analytics.loading && !analytics.error;

  return (
    <div className="page-stack">
      <PageHeader title="Аналитика" subtitle="Статистика обучения и рекомендации" />

      <Card title="Параметры отчёта">
        <div className="filter-bar filter-bar-wrap">
          <Field label="Тип отчёта">
            <select value={mode} onChange={(event) => setMode(event.target.value as Mode)}>
              <option value="course">По курсу</option>
              <option value="group">По группе</option>
            </select>
          </Field>
          {mode === "course" ? (
            <Field label="Курс">
              <select value={courseId} onChange={(event) => setCourseId(event.target.value)}>
                <option value="">Выберите курс</option>
                {courses.map((course) => (
                  <option key={course.id} value={course.id}>{course.title}</option>
                ))}
              </select>
            </Field>
          ) : (
            <Field label="Группа">
              <input
                value={group}
                onChange={(event) => setGroup(event.target.value)}
                placeholder="Например, ИУ5-31Б"
              />
            </Field>
          )}
          <Field label="Период">
            <select value={period} onChange={(event) => setPeriod(event.target.value)}>
              {PERIODS.map((item) => (
                <option key={item.value} value={item.value}>{item.label}</option>
              ))}
            </select>
          </Field>
        </div>
      </Card>

      {downloadError && <InlineMessage kind="error">{downloadError}</InlineMessage>}
      {needsSelection && (
        <StatusMessage
          error={null}
          loading={false}
          empty
          emptyText={mode === "course" ? "Выберите курс" : "Укажите название группы"}
        />
      )}
      {!needsSelection && (
        <AnalyticsView
          data={analytics.data}
          loading={analytics.loading}
          error={analytics.error}
          onRetry={analytics.reload}
          onDownloadCsv={mode === "course" && courseId ? () => void handleDownload("csv") : undefined}
          onDownloadPdf={mode === "course" && courseId ? () => void handleDownload("pdf") : undefined}
          downloading={downloading}
        />
      )}

      {can(["admin"]) && (
        <p className="muted small-text">
          Администратор видит аналитику по всем курсам.
        </p>
      )}
    </div>
  );
}

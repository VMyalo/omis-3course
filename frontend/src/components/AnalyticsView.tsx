import { Button, BarChart, Card, StatCard, StatusMessage } from "./ui";
import type { AnalyticsData } from "../types";

function metric(value: number | null | undefined, suffix = ""): string {
  if (typeof value !== "number" || Number.isNaN(value)) return "—";
  return `${Number.isInteger(value) ? value : value.toFixed(1)}${suffix}`;
}

export function AnalyticsView({
  data,
  loading,
  error,
  onRetry,
  onDownloadCsv,
  onDownloadPdf,
  downloading = false,
}: {
  data: AnalyticsData | null;
  loading: boolean;
  error: string | null;
  onRetry?: () => void;
  onDownloadCsv?: () => void;
  onDownloadPdf?: () => void;
  downloading?: boolean;
}) {
  return (
    <div className="page-stack">
      <StatusMessage error={error} loading={loading} onRetry={onRetry} />
      {data && (
        <>
          <div className="stat-grid stat-grid-3">
            <StatCard label="Студентов" value={metric(data.students_count)} icon="👥" />
            <StatCard label="Средняя оценка" value={metric(data.average_grade)} icon="🎯" hint="из 100" />
            <StatCard label="Сдача заданий" value={metric(data.assignment_completion_pct, "%")} icon="✓" />
            <StatCard label="Прохождение курса" value={metric(data.course_completion_pct, "%")} icon="▤" />
            <StatCard label="Вовлечённость" value={metric(data.engagement_minutes, " мин")} icon="◷" />
            <StatCard label="Сообщений в обсуждениях" value={data.discussion_activity ?? 0} icon="💬" />
            <StatCard label="Проблемных тем" value={data.error_topics?.length ?? 0} icon="!" />
          </div>

          <div className="two-column">
            <Card title="Ошибки по темам" subtitle="На что стоит обратить внимание">
              <BarChart
                items={(data.error_topics ?? []).map((item) => ({ label: item.topic, value: item.count }))}
              />
            </Card>
            <div className="page-stack">
              <Card title="Рекомендация">
                {data.suggestion ? (
                  <p className="suggestion">💡 {data.suggestion}</p>
                ) : (
                  <p className="muted">Рекомендаций пока нет — данные накапливаются.</p>
                )}
              </Card>
              <Card title="Экспорт отчёта" subtitle="Доступно только для курса">
                <div className="button-row">
                  <Button
                    variant="secondary"
                    onClick={onDownloadCsv}
                    disabled={!onDownloadCsv || downloading}
                    loading={downloading}
                  >
                    Скачать CSV
                  </Button>
                  <Button
                    variant="secondary"
                    onClick={onDownloadPdf}
                    disabled={!onDownloadPdf || downloading}
                    loading={downloading}
                  >
                    Скачать PDF
                  </Button>
                </div>
                {!onDownloadCsv && <p className="muted small-text">Выберите курс, чтобы скачать отчёт.</p>}
              </Card>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

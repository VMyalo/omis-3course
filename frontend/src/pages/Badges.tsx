import { api } from "../api/client";
import { Card, PageHeader, Pill, ProgressBar, StatCard, StatusMessage } from "../components/ui";
import { useRequest } from "../hooks/useRequest";

const BADGE_ICONS: Record<string, string> = {
  footprints: "👣",
  clipboard: "📋",
  "life-buoy": "🛟",
  trophy: "🏆",
  star: "⭐",
};

export function Badges() {
  const progress = useRequest(() => api.gamification.me(), []);
  const badges = useRequest(() => api.gamification.badges(), []);

  const earned = new Set((progress.data?.badges ?? []).map((badge) => badge.code));
  const allBadges = badges.data ?? [];

  return (
    <div className="page-stack">
      <PageHeader title="Достижения" subtitle="Награды за обучение и активность" />

      <div className="stat-grid stat-grid-3">
        <StatCard label="Ваш XP" value={progress.data?.xp ?? "—"} icon="✦" />
        <StatCard label="Место в рейтинге" value={progress.data?.rank ? `#${progress.data.rank}` : "—"} icon="★" />
        <StatCard label="Получено наград" value={`${earned.size} / ${allBadges.length || "—"}`} icon="◆" />
      </div>

      <Card title="Прогресс">
        <StatusMessage error={progress.error} loading={progress.loading} onRetry={progress.reload} />
        {progress.data && (
          <ProgressBar
            value={Math.min(100, (progress.data.xp % 500) / 5)}
            label="До следующего уровня (каждые 500 XP)"
          />
        )}
      </Card>

      <Card title="Все достижения">
        <StatusMessage
          error={badges.error}
          loading={badges.loading}
          onRetry={badges.reload}
          empty={allBadges.length === 0}
          emptyText="Список достижений пока пуст"
        />
        {allBadges.length > 0 && (
          <div className="badge-grid">
            {allBadges.map((badge) => {
              const unlocked = earned.has(badge.code);
              return (
                <div key={badge.id} className={`badge-card ${unlocked ? "badge-unlocked" : "badge-locked"}`}>
                  <span className="badge-card-icon">{BADGE_ICONS[badge.icon] ?? "🏅"}</span>
                  <div className="badge-card-body">
                    <div className="badge-card-title">
                      <strong>{badge.name}</strong>
                      {unlocked ? <Pill tone="success">Получено</Pill> : <Pill>Заблокировано</Pill>}
                    </div>
                    <p className="muted">{badge.description}</p>

                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}

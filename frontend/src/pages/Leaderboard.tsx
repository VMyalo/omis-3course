import { Link } from "react-router-dom";
import { api } from "../api/client";
import { Card, PageHeader, Pill, RolePill, StatusMessage } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useRequest } from "../hooks/useRequest";

const MEDALS = ["🥇", "🥈", "🥉"];

export function Leaderboard() {
  const { user } = useAuth();
  const { data, error, loading, reload } = useRequest(() => api.users.leaderboard(), []);

  const entries = data ?? [];
  const top = entries.slice(0, 3);

  return (
    <div className="page-stack">
      <PageHeader title="Рейтинг" subtitle="Студенты и преподаватели с наибольшим количеством XP" />

      {loading && <StatusMessage error={null} loading onRetry={reload} />}
      {error && <StatusMessage error={error} loading={false} onRetry={reload} />}
      {!loading && !error && (
        <>
          {top.length > 0 && (
            <div className="podium">
              {top.map((entry, index) => (
                <div key={entry.id} className={`podium-card podium-${index + 1}`}>
                  <span className="podium-medal">{MEDALS[index]}</span>
                  <span className="avatar avatar-lg">{entry.full_name.slice(0, 1).toUpperCase()}</span>
                  <strong>{entry.full_name}</strong>
                  <span className="podium-xp">✦ {entry.xp} XP</span>
                  <span className="muted small-text">Место #{index + 1}</span>
                </div>
              ))}
            </div>
          )}

          <Card title="Таблица рейтинга">
            <StatusMessage
              error={null}
              loading={false}
              empty={entries.length === 0}
              emptyText="Рейтинг пока пуст"
            />
            {entries.length > 0 && (
              <div className="table-wrap">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Место</th>
                      <th>Участник</th>
                      <th>Роль</th>
                      <th>XP</th>
                    </tr>
                  </thead>
                  <tbody>
                    {entries.map((entry, index) => {
                      const rank = entry.rank ?? index + 1;
                      return (
                      <tr key={entry.id} className={entry.id === user?.id ? "row-highlight" : ""}>
                        <td>
                          {rank <= 3 ? MEDALS[rank - 1] : `#${rank}`}
                        </td>
                        <td>
                          <div className="table-person">
                            <span className="avatar avatar-sm">{entry.full_name.slice(0, 1).toUpperCase()}</span>
                            <span>
                              {entry.full_name}
                              {entry.id === user?.id && <Pill tone="info">это вы</Pill>}
                            </span>
                          </div>
                        </td>
                        <td><RolePill role={entry.role} /></td>
                        <td><strong>{entry.xp}</strong></td>
                      </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Card>

          <div className="center-row">
            <Link to="/badges" className="text-link">Посмотреть достижения →</Link>
          </div>
        </>
      )}
    </div>
  );
}

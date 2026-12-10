import { useState } from "react";
import { api } from "../api/client";
import { Button, Card, InlineMessage, PageHeader, Pill, StatusMessage } from "../components/ui";
import { useRequest } from "../hooks/useRequest";
import type { Notification } from "../types";
import { formatDate, getErrorMessage } from "../utils";

export function Notifications() {
  const { data, error, loading, reload } = useRequest<Notification[]>(
    () => api.notifications.list(),
    [],
  );
  const [onlyUnread, setOnlyUnread] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const items = data ?? [];
  const unread = items.filter((item) => !item.is_read);
  const visible = onlyUnread ? unread : items;

  const markRead = async (id: number) => {
    setBusyId(id);
    setActionError(null);
    try {
      await api.notifications.read(id);
      reload();
    } catch (cause) {
      setActionError(getErrorMessage(cause));
    } finally {
      setBusyId(null);
    }
  };

  const markAll = async () => {
    setBulkBusy(true);
    setActionError(null);
    try {
      await Promise.all(unread.map((item) => api.notifications.read(item.id)));
      reload();
    } catch (cause) {
      setActionError(getErrorMessage(cause));
    } finally {
      setBulkBusy(false);
    }
  };

  return (
    <div className="page-stack">
      <PageHeader
        title="Уведомления"
        subtitle={`${unread.length} непрочитанных`}
        actions={
          unread.length > 0 ? (
            <Button variant="secondary" onClick={markAll} loading={bulkBusy}>
              Отметить все прочитанными
            </Button>
          ) : undefined
        }
      />

      {actionError && <InlineMessage kind="error">{actionError}</InlineMessage>}

      <Card
        title="Все уведомления"
        actions={
          <label className="check-control">
            <input
              type="checkbox"
              checked={onlyUnread}
              onChange={(event) => setOnlyUnread(event.target.checked)}
            />
            Только непрочитанные
          </label>
        }
      >
        <StatusMessage
          error={error}
          loading={loading}
          onRetry={reload}
          empty={visible.length === 0}
          emptyText={onlyUnread ? "Непрочитанных уведомлений нет" : "Уведомлений пока нет"}
        />
        {visible.length > 0 && (
          <div className="list-stack">
            {visible.map((item) => (
              <div
                key={item.id}
                className={`notification-item ${item.is_read ? "" : "notification-unread"}`}
              >
                <span className="notification-icon" aria-hidden="true">{item.is_read ? "◌" : "●"}</span>
                <div className="notification-body">
                  <div className="notification-head">
                    <strong>{item.title}</strong>
                    {!item.is_read && <Pill tone="info">Новое</Pill>}
                  </div>
                  <p>{item.message}</p>
                  <small className="muted">{formatDate(item.created_at)}</small>
                </div>
                {!item.is_read && (
                  <Button small variant="ghost" onClick={() => markRead(item.id)} loading={busyId === item.id}>
                    Прочитано
                  </Button>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

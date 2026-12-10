import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "../../api/client";
import type { ChatMessage } from "../../types";
import { formatShortDate, getErrorMessage } from "../../utils";
import { Loader } from "../Loader";
import { Button, Card, Field, InlineMessage, StatusMessage } from "../ui";

export function ChatTab({
  courseId,
  currentUserId,
}: {
  courseId: number;
  currentUserId: number | null;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [content, setContent] = useState("");
  const [sending, setSending] = useState(false);
  const listRef = useRef<HTMLDivElement | null>(null);

  const load = useCallback(() => {
    api.courses
      .chat(courseId, 50)
      .then((list) => {
        setMessages(list);
        setError(null);
      })
      .catch((cause: unknown) => setError(getErrorMessage(cause)))
      .finally(() => setLoading(false));
  }, [courseId]);

  useEffect(() => {
    setLoading(true);
    load();
    const interval = window.setInterval(load, 5000);
    return () => window.clearInterval(interval);
  }, [load]);

  useEffect(() => {
    const element = listRef.current;
    if (element) element.scrollTop = element.scrollHeight;
  }, [messages.length]);

  const handleSend = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const text = content.trim();
    if (!text) return;
    setSending(true);
    setError(null);
    try {
      const message = await api.courses.sendChatMessage(courseId, text);
      setMessages((prev) => [...prev, message]);
      setContent("");
    } catch (cause) {
      setError(getErrorMessage(cause));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="page-stack">
      <Card title="Чат курса" subtitle="Сообщения обновляются автоматически каждые 5 секунд">
        {error && (
          <div className="chat-error">
            <InlineMessage kind="error">{error}</InlineMessage>
            <Button variant="secondary" small onClick={load}>Повторить</Button>
          </div>
        )}

        {loading ? (
          <Loader text="Загружаем сообщения..." />
        ) : messages.length === 0 ? (
          <StatusMessage error={null} loading={false} empty emptyText="Сообщений пока нет. Начните обсуждение!" />
        ) : (
          <div className="chat-list" ref={listRef}>
            {messages.map((message) => {
              const own = message.author_id === currentUserId;
              return (
                <div key={message.id} className={`chat-message ${own ? "chat-own" : ""}`}>
                  <div className="chat-message-head">
                    <strong>{own ? "Вы" : (message.author_name ?? `Участник #${message.author_id}`)}</strong>
                    <span className="muted small-text">{formatShortDate(message.created_at)}</span>
                  </div>
                  <p>{message.content}</p>
                </div>
              );
            })}
          </div>
        )}

        <form onSubmit={handleSend} className="chat-form">
          <Field label="Сообщение">
            <textarea
              value={content}
              onChange={(event) => setContent(event.target.value)}
              rows={2}
              placeholder="Напишите сообщение..."
            />
          </Field>
          <Button type="submit" loading={sending} disabled={!content.trim()}>Отправить</Button>
        </form>
      </Card>
    </div>
  );
}

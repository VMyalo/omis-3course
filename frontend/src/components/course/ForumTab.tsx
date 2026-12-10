import { useState, type FormEvent } from "react";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useRequest } from "../../hooks/useRequest";
import { formatShortDate, getErrorMessage } from "../../utils";
import {
  Button,
  Card,
  Field,
  InlineMessage,
  Modal,
  Pill,
  StatusMessage,
} from "../ui";

export function ForumTab({ courseId, isTeacher }: { courseId: number; isTeacher: boolean }) {
  const { user } = useAuth();
  const threads = useRequest(() => api.courses.threads(courseId), [courseId]);
  const lessons = useRequest(() => api.courses.lessons(courseId), [courseId]);
  const [activeId, setActiveId] = useState<number | null>(null);
  const detail = useRequest(
    () => (activeId === null ? Promise.resolve(null) : api.threads.get(activeId)),
    [activeId],
  );

  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [lessonId, setLessonId] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [formLoading, setFormLoading] = useState(false);

  const [reply, setReply] = useState("");
  const [busy, setBusy] = useState(false);
  const [actionMessage, setActionMessage] = useState<{ text: string; kind: "success" | "error" } | null>(null);

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    setFormLoading(true);
    try {
      const thread = await api.courses.createThread(courseId, {
        title: title.trim(),
        content: content.trim(),
        ...(lessonId ? { lesson_id: Number(lessonId) } : {}),
      });
      setTitle("");
      setContent("");
      setLessonId("");
      setCreateOpen(false);
      threads.reload();
      setActiveId(thread.id);
      setActionMessage({ text: "Обсуждение создано", kind: "success" });
    } catch (cause) {
      setFormError(getErrorMessage(cause));
    } finally {
      setFormLoading(false);
    }
  };

  const handleReply = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (activeId === null || !reply.trim()) return;
    setBusy(true);
    setActionMessage(null);
    try {
      await api.threads.post(activeId, reply.trim());
      setReply("");
      detail.reload();
      threads.reload();
    } catch (cause) {
      setActionMessage({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setBusy(false);
    }
  };

  const handleAccept = async (postId: number) => {
    if (activeId === null) return;
    setBusy(true);
    setActionMessage(null);
    try {
      await api.threads.accept(activeId, postId);
      detail.reload();
      threads.reload();
      setActionMessage({ text: "Ответ отмечен как принятый", kind: "success" });
    } catch (cause) {
      setActionMessage({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page-stack">
      <div className="button-row button-row-between">
        <Button variant="ghost" small onClick={() => setActiveId(null)} disabled={activeId === null}>
          ← Все обсуждения
        </Button>
        <Button small onClick={() => setCreateOpen(true)}>+ Новое обсуждение</Button>
      </div>
      {actionMessage && <InlineMessage kind={actionMessage.kind}>{actionMessage.text}</InlineMessage>}

      {activeId === null && (
        <Card title="Обсуждения курса">
          <StatusMessage
            error={threads.error}
            loading={threads.loading}
            onRetry={threads.reload}
            empty={(threads.data ?? []).length === 0}
            emptyText="Обсуждений пока нет — создайте первое"
          />
          {(threads.data ?? []).length > 0 && (
            <div className="list-stack">
              {(threads.data ?? []).map((thread) => (
                <button
                  type="button"
                  key={thread.id}
                  className="thread-item"
                  onClick={() => setActiveId(thread.id)}
                >
                  <div className="thread-item-main">
                    <strong>{thread.title}</strong>
                    <span className="muted small-text">
                      Ответов: {thread.posts?.length ?? 0} · {formatShortDate(thread.created_at)}
                    </span>
                  </div>
                  {thread.solved && <Pill tone="success">Решено</Pill>}
                </button>
              ))}
            </div>
          )}
        </Card>
      )}

      {activeId !== null && (
        <>
          <StatusMessage error={detail.error} loading={detail.loading} onRetry={detail.reload} />
          {detail.data && (
            <>
              <Card
                title={detail.data.title}
                subtitle={`Ответов: ${detail.data.posts.length} · ${formatShortDate(detail.data.created_at)}`}
                actions={detail.data.solved ? <Pill tone="success">Решено</Pill> : <Pill tone="warning">Открыто</Pill>}
              >
                <div className="list-stack">
                  {detail.data.posts.length === 0 && (
                    <p className="muted">Пока нет ответов. Будьте первым!</p>
                  )}
                  {detail.data.posts.map((post) => (
                    <div key={post.id} className={`post-card ${post.is_accepted ? "post-accepted" : ""}`}>
                      <div className="post-head">
                        <strong>{post.author_name ?? `Участник #${post.author_id}`}</strong>
                        <span className="muted small-text">{formatShortDate(post.created_at)}</span>
                        {post.is_accepted && <Pill tone="success">✓ Лучший ответ</Pill>}
                      </div>
                      <p>{post.content}</p>
                      {!post.is_accepted && post.author_id !== user?.id && (
                        <Button small variant="secondary" onClick={() => handleAccept(post.id)} loading={busy}>
                          {isTeacher ? "Принять ответ" : "Отметить решением"}
                        </Button>
                      )}
                    </div>
                  ))}
                </div>
              </Card>

              <Card title="Ответить">
                <form onSubmit={handleReply} className="form-stack">
                  <Field label="Ваш ответ">
                    <textarea
                      value={reply}
                      onChange={(event) => setReply(event.target.value)}
                      rows={3}
                      required
                      placeholder="Напишите ответ или уточняющий вопрос"
                    />
                  </Field>
                  <div>
                    <Button type="submit" loading={busy} disabled={!reply.trim()}>Отправить</Button>
                  </div>
                </form>
              </Card>
            </>
          )}
        </>
      )}

      {createOpen && (
        <Modal title="Новое обсуждение" onClose={() => setCreateOpen(false)}>
          <form onSubmit={handleCreate} className="form-stack">
            <Field label="Заголовок">
              <input value={title} onChange={(event) => setTitle(event.target.value)} required />
            </Field>
            <Field label="Сообщение">
              <textarea value={content} onChange={(event) => setContent(event.target.value)} rows={5} required />
            </Field>
            <Field label="Урок" hint="Необязательно">
              <select value={lessonId} onChange={(event) => setLessonId(event.target.value)}>
                <option value="">Без привязки к уроку</option>
                {(lessons.data ?? []).map((lesson) => (
                  <option key={lesson.id} value={lesson.id}>{lesson.title}</option>
                ))}
              </select>
            </Field>
            {formError && <InlineMessage kind="error">{formError}</InlineMessage>}
            <div className="form-actions">
              <Button type="button" variant="ghost" onClick={() => setCreateOpen(false)}>Отмена</Button>
              <Button type="submit" loading={formLoading}>Создать</Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}

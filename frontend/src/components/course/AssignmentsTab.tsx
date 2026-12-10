import { useEffect, useState, type FormEvent } from "react";
import { api } from "../../api/client";
import { useRequest } from "../../hooks/useRequest";
import type { Submission } from "../../types";
import { formatDate, getErrorMessage, toIsoDateTime, toLocalDateTimeInput } from "../../utils";
import {
  Button,
  Card,
  Field,
  InlineMessage,
  Modal,
  Pill,
  StatusMessage,
} from "../ui";

export function AssignmentsTab({
  courseId,
  isTeacher,
  currentUserId,
}: {
  courseId: number;
  isTeacher: boolean;
  currentUserId: number | null;
}) {
  const assignments = useRequest(() => api.courses.assignments(courseId), [courseId]);
  const mine = useRequest<Submission[]>(
    () => (isTeacher ? Promise.resolve([]) : api.assignments.mine()),
    [isTeacher, currentUserId],
  );

  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [submissions, setSubmissions] = useState<Record<number, Submission[]>>({});
  const [submissionsError, setSubmissionsError] = useState<string | null>(null);
  const [submissionsLoading, setSubmissionsLoading] = useState(false);
  const [submitContent, setSubmitContent] = useState<Record<number, string>>({});
  const [busyId, setBusyId] = useState<number | null>(null);
  const [gradeDraft, setGradeDraft] = useState<Record<number, { score: string; feedback: string }>>({});
  const [notice, setNotice] = useState<{ text: string; kind: "success" | "error" } | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [deadline, setDeadline] = useState(() =>
    toLocalDateTimeInput(new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString()),
  );
  const [maxScore, setMaxScore] = useState("100");
  const [formError, setFormError] = useState<string | null>(null);
  const [formLoading, setFormLoading] = useState(false);

  const reloadSubmissions = () => {
    if (expandedId === null) return;
    setSubmissionsLoading(true);
    setSubmissionsError(null);
    api.assignments
      .submissions(expandedId)
      .then((list) => setSubmissions((prev) => ({ ...prev, [expandedId]: list })))
      .catch((cause: unknown) => setSubmissionsError(getErrorMessage(cause)))
      .finally(() => setSubmissionsLoading(false));
  };

  useEffect(() => {
    if (!isTeacher || expandedId === null) return;
    setSubmissionsLoading(true);
    setSubmissionsError(null);
    api.assignments
      .submissions(expandedId)
      .then((list) => setSubmissions((prev) => ({ ...prev, [expandedId]: list })))
      .catch((cause: unknown) => setSubmissionsError(getErrorMessage(cause)))
      .finally(() => setSubmissionsLoading(false));
  }, [expandedId, isTeacher]);

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    setFormLoading(true);
    try {
      await api.courses.addAssignment(courseId, {
        title: title.trim(),
        description: description.trim(),
        deadline: toIsoDateTime(deadline),
        ...(maxScore ? { max_score: Number(maxScore) } : {}),
      });
      setTitle("");
      setDescription("");
      setMaxScore("100");
      setCreateOpen(false);
      await assignments.reload();
      setNotice({ text: "Задание создано", kind: "success" });
    } catch (cause) {
      setFormError(getErrorMessage(cause));
    } finally {
      setFormLoading(false);
    }
  };

  const handleStudentSubmit = async (assignmentId: number) => {
    const content = (submitContent[assignmentId] ?? "").trim();
    if (!content) return;
    setBusyId(assignmentId);
    setNotice(null);
    try {
      await api.assignments.submit(assignmentId, content);
      setSubmitContent((prev) => ({ ...prev, [assignmentId]: "" }));
      await mine.reload();
      setNotice({ text: "Работа отправлена", kind: "success" });
    } catch (cause) {
      setNotice({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setBusyId(null);
    }
  };

  const handleGrade = async (submissionId: number) => {
    const draft = gradeDraft[submissionId];
    if (!draft) return;
    setBusyId(submissionId);
    setNotice(null);
    try {
      await api.submissions.grade(submissionId, Number(draft.score), draft.feedback.trim());
      setNotice({ text: "Оценка сохранена", kind: "success" });
      reloadSubmissions();
    } catch (cause) {
      setNotice({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setBusyId(null);
    }
  };

  const handleNotify = async () => {
    setBusyId(-1);
    setNotice(null);
    try {
      const result = await api.assignments.notifyOverdue();
      setNotice({ text: `Отправлено уведомлений: ${result.notified}`, kind: "success" });
    } catch (cause) {
      setNotice({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setBusyId(null);
    }
  };

  const list = assignments.data ?? [];
  const mySubmissions = mine.data ?? [];

  return (
    <div className="page-stack">
      <div className="button-row button-row-end">
        {isTeacher && (
          <>
            <Button variant="secondary" small onClick={handleNotify} loading={busyId === -1}>
              Напомнить просрочившим
            </Button>
            <Button small onClick={() => setCreateOpen(true)}>+ Задание</Button>
          </>
        )}
      </div>
      {notice && <InlineMessage kind={notice.kind}>{notice.text}</InlineMessage>}

      <StatusMessage
        error={assignments.error}
        loading={assignments.loading}
        onRetry={assignments.reload}
        empty={list.length === 0}
        emptyText="Заданий пока нет"
      />

      {list.map((assignment) => {
        const mySubmission = !isTeacher
          ? mySubmissions.find((item) => item.assignment_id === assignment.id)
          : undefined;
        const isExpired = new Date(assignment.deadline).getTime() < Date.now();
        return (
          <Card
            key={assignment.id}
            title={assignment.title}
            subtitle={`Срок: ${formatDate(assignment.deadline)}${isExpired ? " (просрочено)" : ""}`}
            actions={<Pill tone={isExpired ? "danger" : "info"}>Макс. {assignment.max_score ?? 100} б.</Pill>}
          >
            <p>{assignment.description}</p>

            {!isTeacher && (
              <div className="assignment-submit">
                {mySubmission ? (
                  <div className="result-box">
                    <Pill tone={mySubmission.score === null ? "warning" : "success"}>
                      {mySubmission.score === null ? "На проверке" : `Оценка: ${mySubmission.score}`}
                    </Pill>
                    {mySubmission.is_late && <Pill tone="danger">Сдано позже срока</Pill>}
                    {mySubmission.feedback && <p>{mySubmission.feedback}</p>}
                  </div>
                ) : (
                  <>
                    <Field label="Ваш ответ">
                      <textarea
                        rows={4}
                        value={submitContent[assignment.id] ?? ""}
                        onChange={(event) =>
                          setSubmitContent((prev) => ({ ...prev, [assignment.id]: event.target.value }))
                        }
                        placeholder="Текст ответа или ссылка на работу"
                      />
                    </Field>
                    <Button
                      small
                      onClick={() => handleStudentSubmit(assignment.id)}
                      loading={busyId === assignment.id}
                      disabled={!(submitContent[assignment.id] ?? "").trim()}
                    >
                      Отправить работу
                    </Button>
                  </>
                )}
              </div>
            )}

            {isTeacher && (
              <div className="assignment-teacher">
                <Button
                  variant="secondary"
                  small
                  onClick={() => setExpandedId((prev) => (prev === assignment.id ? null : assignment.id))}
                >
                  {expandedId === assignment.id ? "Скрыть сдачи" : "Посмотреть сдачи"}
                </Button>
                {expandedId === assignment.id && (
                  <div className="list-stack submission-list">
                    {submissionsError && <InlineMessage kind="error">{submissionsError}</InlineMessage>}
                    {submissionsLoading && <p className="muted">Загрузка сдач...</p>}
                    {!submissionsLoading && (submissions[assignment.id] ?? []).length === 0 && (
                      <p className="muted">Работ пока нет.</p>
                    )}
                    {(submissions[assignment.id] ?? []).map((submission) => {
                      const draft = gradeDraft[submission.id] ?? {
                        score: submission.score === null ? "" : String(submission.score),
                        feedback: submission.feedback ?? "",
                      };
                      return (
                        <div key={submission.id} className="submission-card">
                          <div className="submission-head">
                            <strong>{submission.student_name ?? `Студент #${submission.student_id}`}</strong>
                            <span className="muted small-text">{formatDate(submission.submitted_at)}</span>
                            {submission.is_late && <Pill tone="danger">Опоздание</Pill>}
                            {submission.score !== null && <Pill tone="success">{submission.score} б.</Pill>}
                          </div>
                          <p className="submission-content">{submission.content}</p>
                          {submission.feedback && <p className="muted small-text">Отзыв: {submission.feedback}</p>}
                          <div className="grade-row">
                            <input
                              type="number"
                              aria-label="Оценка"
                              value={draft.score}
                              onChange={(event) =>
                                setGradeDraft((prev) => ({
                                  ...prev,
                                  [submission.id]: { ...draft, score: event.target.value },
                                }))
                              }
                              placeholder="Балл"
                            />
                            <input
                              type="text"
                              aria-label="Отзыв"
                              value={draft.feedback}
                              onChange={(event) =>
                                setGradeDraft((prev) => ({
                                  ...prev,
                                  [submission.id]: { ...draft, feedback: event.target.value },
                                }))
                              }
                              placeholder="Комментарий"
                            />
                            <Button
                              small
                              onClick={() => handleGrade(submission.id)}
                              loading={busyId === submission.id}
                              disabled={!draft.score}
                            >
                              Оценить
                            </Button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
          </Card>
        );
      })}

      {createOpen && (
        <Modal title="Новое задание" onClose={() => setCreateOpen(false)}>
          <form onSubmit={handleCreate} className="form-stack">
            <Field label="Название">
              <input value={title} onChange={(event) => setTitle(event.target.value)} required />
            </Field>
            <Field label="Описание">
              <textarea value={description} onChange={(event) => setDescription(event.target.value)} rows={4} required />
            </Field>
            <div className="form-row">
              <Field label="Срок сдачи">
                <input
                  type="datetime-local"
                  value={deadline}
                  onChange={(event) => setDeadline(event.target.value)}
                  required
                />
              </Field>
              <Field label="Максимальный балл">
                <input type="number" min={0} value={maxScore} onChange={(event) => setMaxScore(event.target.value)} />
              </Field>
            </div>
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

import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useRequest } from "../../hooks/useRequest";
import type { Lesson, LessonResult } from "../../types";
import { getErrorMessage } from "../../utils";
import {
  Button,
  Card,
  Field,
  InlineMessage,
  Modal,
  Pill,
  ProgressBar,
  StatusMessage,
} from "../ui";

export function LessonsTab({ courseId, isTeacher }: { courseId: number; isTeacher: boolean }) {
  const { refresh } = useAuth();
  const course = useRequest(() => api.courses.get(courseId), [courseId]);
  const lessons = useRequest(() => api.courses.lessons(courseId), [courseId]);

  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [choice, setChoice] = useState<string>("");
  const [result, setResult] = useState<{ lessonId: number; data: LessonResult } | null>(null);
  const [completing, setCompleting] = useState(false);
  const [actionMessage, setActionMessage] = useState<{ text: string; kind: "success" | "error" } | null>(null);
  const openedAt = useRef(Date.now());

  const [moduleOpen, setModuleOpen] = useState(false);
  const [lessonOpen, setLessonOpen] = useState(false);
  const [moduleTitle, setModuleTitle] = useState("");
  const [modulePosition, setModulePosition] = useState("");
  const [lessonModuleId, setLessonModuleId] = useState("");
  const [lessonTitle, setLessonTitle] = useState("");
  const [lessonContent, setLessonContent] = useState("");
  const [lessonType, setLessonType] = useState("text");
  const [lessonDuration, setLessonDuration] = useState("");
  const [lessonPosition, setLessonPosition] = useState("");
  const [prompt, setPrompt] = useState("");
  const [options, setOptions] = useState("");
  const [correct, setCorrect] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [formLoading, setFormLoading] = useState(false);
  const [movingId, setMovingId] = useState<number | null>(null);

  const lessonList = lessons.data ?? [];
  const modules = course.data?.modules ?? [];

  useEffect(() => {
    if (selectedId === null && lessonList.length > 0) {
      setSelectedId(lessonList[0].id);
    }
  }, [lessonList, selectedId]);

  useEffect(() => {
    openedAt.current = Date.now();
    setChoice("");
    setResult(null);
  }, [selectedId]);

  const selected = lessonList.find((lesson) => lesson.id === selectedId) ?? null;
  const hasInteraction = Boolean(selected?.interaction_prompt && (selected.interaction_options?.length ?? 0) > 0);

  const handleComplete = async () => {
    if (!selected) return;
    setCompleting(true);
    setActionMessage(null);
    try {
      const seconds = Math.max(1, Math.round((Date.now() - openedAt.current) / 1000));
      const data = await api.lessons.complete(selected.id, choice || null, seconds);
      setResult({ lessonId: selected.id, data });
      await refresh();
      void course.reload();
      setActionMessage({
        text: `Урок завершён! +${data.xp_earned} XP. Прогресс курса: ${data.progress_pct}%`,
        kind: "success",
      });
    } catch (cause) {
      setActionMessage({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setCompleting(false);
    }
  };

  const handleCreateModule = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    setFormLoading(true);
    try {
      await api.courses.addModule(courseId, {
        title: moduleTitle.trim(),
        ...(modulePosition ? { position: Number(modulePosition) } : {}),
      });
      setModuleTitle("");
      setModulePosition("");
      setModuleOpen(false);
      course.reload();
    } catch (cause) {
      setFormError(getErrorMessage(cause));
    } finally {
      setFormLoading(false);
    }
  };

  const moveLesson = async (lesson: Lesson, dir: -1 | 1) => {
    if (movingId !== null) return;
    const module = modules.find((m) => (m.lessons ?? []).some((l) => l.id === lesson.id));
    const siblings = [...(module?.lessons ?? lessonList)].sort(
      (a, b) => (a.position ?? 0) - (b.position ?? 0) || a.id - b.id,
    );
    const idx = siblings.findIndex((l) => l.id === lesson.id);
    const swapWith = siblings[idx + dir];
    if (!swapWith) return;
    // Нормализуем позиции, чтобы swap работал даже когда у всех position=0.
    const swapped = [...siblings];
    const [movedItem] = swapped.splice(idx, 1);
    swapped.splice(idx + dir, 0, movedItem);
    const updates = swapped
      .map((l, i) => ({ id: l.id, position: i + 1 }))
      .filter((u) => siblings.find((s) => s.id === u.id)?.position !== u.position);
    setMovingId(lesson.id);
    try {
      const finalUpdates = updates.length > 0 ? updates : [
        { id: lesson.id, position: idx + dir + 1 },
        { id: swapWith.id, position: idx + 1 },
      ];
      await Promise.all(finalUpdates.map((u) => api.courses.updateLesson(u.id, { position: u.position })));
      await Promise.all([lessons.reload(), course.reload()]);
    } catch (cause) {
      setActionMessage({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setMovingId(null);
    }
  };

  const deleteLesson = async (lesson: Lesson) => {
    if (!window.confirm(`Удалить урок "${lesson.title}"?`)) return;
    try {
      await api.courses.deleteLesson(lesson.id);
      if (selectedId === lesson.id) setSelectedId(null);
      await lessons.reload();
      await course.reload();
      setActionMessage({ text: "Урок удалён", kind: "success" });
    } catch (cause) {
      setActionMessage({ text: getErrorMessage(cause), kind: "error" });
    }
  };

  const moveModule = async (moduleId: number, dir: -1 | 1) => {
    if (movingId !== null) return;
    const ordered = [...modules].sort((a, b) => (a.position ?? 0) - (b.position ?? 0) || a.id - b.id);
    const idx = ordered.findIndex((m) => m.id === moduleId);
    const swapWith = ordered[idx + dir];
    if (!swapWith) return;
    const swapped = [...ordered];
    const [movedItem] = swapped.splice(idx, 1);
    swapped.splice(idx + dir, 0, movedItem);
    const updates = swapped
      .map((m, i) => ({ id: m.id, position: i + 1 }))
      .filter((u) => ordered.find((s) => s.id === u.id)?.position !== u.position);
    setMovingId(moduleId);
    try {
      const finalUpdates = updates.length > 0 ? updates : [
        { id: moduleId, position: idx + dir + 1 },
        { id: swapWith.id, position: idx + 1 },
      ];
      await Promise.all(finalUpdates.map((u) => api.courses.updateModule(u.id, { position: u.position })));
      await Promise.all([course.reload(), lessons.reload()]);
    } catch (cause) {
      setActionMessage({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setMovingId(null);
    }
  };

  const deleteModule = async (moduleId: number, title: string) => {
    if (!window.confirm(`Удалить модуль "${title}" и все его уроки?`)) return;
    try {
      await api.courses.deleteModule(moduleId);
      await course.reload();
      await lessons.reload();
      setActionMessage({ text: "Модуль удалён", kind: "success" });
    } catch (cause) {
      setActionMessage({ text: getErrorMessage(cause), kind: "error" });
    }
  };

  const handleCreateLesson = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    if (!lessonModuleId) {
      setFormError("Выберите модуль");
      return;
    }
    setFormLoading(true);
    try {
      await api.courses.addLesson(Number(lessonModuleId), {
        title: lessonTitle.trim(),
        content: lessonContent.trim(),
        content_type: lessonType,
        ...(lessonDuration ? { duration_minutes: Number(lessonDuration) } : {}),
        ...(lessonPosition ? { position: Number(lessonPosition) } : {}),
        ...(prompt.trim() ? { interaction_prompt: prompt.trim() } : {}),
        ...(options.trim()
          ? { interaction_options: options.split(",").map((item) => item.trim()).filter(Boolean) }
          : {}),
        ...(correct.trim() ? { interaction_correct: correct.trim() } : {}),
      });
      setLessonTitle("");
      setLessonContent("");
      setLessonDuration("");
      setLessonPosition("");
      setPrompt("");
      setOptions("");
      setCorrect("");
      setLessonOpen(false);
      lessons.reload();
      course.reload();
      setActionMessage({ text: "Урок добавлен", kind: "success" });
    } catch (cause) {
      setFormError(getErrorMessage(cause));
    } finally {
      setFormLoading(false);
    }
  };

  return (
    <div className="page-stack">
      {isTeacher && (
        <div className="button-row button-row-end">
          <Button variant="secondary" small onClick={() => setModuleOpen(true)}>+ Модуль</Button>
          <Button small onClick={() => setLessonOpen(true)}>+ Урок</Button>
        </div>
      )}

      {actionMessage && <InlineMessage kind={actionMessage.kind}>{actionMessage.text}</InlineMessage>}

      <StatusMessage
        error={lessons.error}
        loading={lessons.loading}
        onRetry={lessons.reload}
        empty={lessonList.length === 0}
        emptyText="В курсе пока нет уроков"
      />

      {lessonList.length > 0 && (
        <div className="lesson-layout">
          <Card title="Содержание курса" className="lesson-sidebar-card">
            <div className="list-stack">
              {modules.length > 0
                ? modules.map((module) => (
                    <div key={module.id} className="module-block">
                      <div className="module-title-row">
                        <div className="module-title">{module.title}</div>
                        {isTeacher && (
                          <div className="mini-actions">
                            <button type="button" className="mini-btn" disabled={movingId !== null} onClick={() => moveModule(module.id, -1)} title="Выше">↑</button>
                            <button type="button" className="mini-btn" disabled={movingId !== null} onClick={() => moveModule(module.id, 1)} title="Ниже">↓</button>
                            <button type="button" className="mini-btn danger" disabled={movingId !== null} onClick={() => deleteModule(module.id, module.title)} title="Удалить">×</button>
                          </div>
                        )}
                      </div>
                      {(module.lessons ?? []).map((lesson, index) => (
                        <LessonLink
                          key={lesson.id}
                          lesson={lesson}
                          index={index}
                          active={lesson.id === selectedId}
                          onClick={() => setSelectedId(lesson.id)}
                        />
                      ))}
                    </div>
                  ))
                : lessonList.map((lesson, index) => (
                    <LessonLink
                      key={lesson.id}
                      lesson={lesson}
                      index={index}
                      active={lesson.id === selectedId}
                      onClick={() => setSelectedId(lesson.id)}
                    />
                  ))}
            </div>
          </Card>

          {selected && (
            <Card
              title={selected.title}
              subtitle={`${selected.duration_minutes ?? 0} мин · ${selected.content_type ?? "text"}`}
              actions={isTeacher ? (
                <div className="button-row">
                  <Button small variant="secondary" disabled={movingId !== null} onClick={() => moveLesson(selected, -1)}>↑</Button>
                  <Button small variant="secondary" disabled={movingId !== null} onClick={() => moveLesson(selected, 1)}>↓</Button>
                  <Button small variant="danger" disabled={movingId !== null} onClick={() => deleteLesson(selected)}>Удалить</Button>
                </div>
              ) : undefined}
            >
              <div className="lesson-content">
                {selected.content.split("\n").map((line, index) => (
                  <p key={index}>{line || "\u00a0"}</p>
                ))}
              </div>

              {hasInteraction && (
                <div className="interaction-box">
                  <h3>Проверьте себя</h3>
                  <p>{selected.interaction_prompt}</p>
                  <div className="radio-stack">
                    {(selected.interaction_options ?? []).map((option) => (
                      <label key={option} className="radio-option">
                        <input
                          type="radio"
                          name={`lesson-${selected.id}`}
                          value={option}
                          checked={choice === option}
                          onChange={() => setChoice(option)}
                        />
                        <span>{option}</span>
                      </label>
                    ))}
                  </div>
                </div>
              )}

              {!isTeacher && (
                <div className="lesson-complete">
                  <Button onClick={handleComplete} loading={completing} disabled={hasInteraction && !choice}>
                    Завершить урок
                  </Button>
                  <span className="muted small-text">Начисление XP и прогресс курса</span>
                </div>
              )}

              {result?.lessonId === selected.id && (
                <div className="result-box">
                  <Pill tone="success">+{result.data.xp_earned} XP</Pill>
                  {result.data.correct !== null && (
                    <Pill tone={result.data.correct ? "success" : "danger"}>
                      {result.data.correct ? "Ответ верный" : "Ответ неверный"}
                    </Pill>
                  )}
                  <ProgressBar value={result.data.progress_pct} label="Прогресс курса" />
                </div>
              )}
            </Card>
          )}
        </div>
      )}

      {moduleOpen && (
        <Modal title="Новый модуль" onClose={() => setModuleOpen(false)}>
          <form onSubmit={handleCreateModule} className="form-stack">
            <Field label="Название модуля">
              <input value={moduleTitle} onChange={(event) => setModuleTitle(event.target.value)} required />
            </Field>
            <Field label="Позиция" hint="Чем меньше число, тем выше модуль">
              <input type="number" min={0} value={modulePosition} onChange={(event) => setModulePosition(event.target.value)} />
            </Field>
            {formError && <InlineMessage kind="error">{formError}</InlineMessage>}
            <div className="form-actions">
              <Button type="button" variant="ghost" onClick={() => setModuleOpen(false)}>Отмена</Button>
              <Button type="submit" loading={formLoading}>Создать</Button>
            </div>
          </form>
        </Modal>
      )}

      {lessonOpen && (
        <Modal title="Новый урок" onClose={() => setLessonOpen(false)}>
          <form onSubmit={handleCreateLesson} className="form-stack">
            <Field label="Модуль">
              <select value={lessonModuleId} onChange={(event) => setLessonModuleId(event.target.value)} required>
                <option value="">Выберите модуль</option>
                {modules.map((module) => (
                  <option key={module.id} value={module.id}>{module.title}</option>
                ))}
              </select>
            </Field>
            <Field label="Название урока">
              <input value={lessonTitle} onChange={(event) => setLessonTitle(event.target.value)} required />
            </Field>
            <Field label="Содержание">
              <textarea value={lessonContent} onChange={(event) => setLessonContent(event.target.value)} rows={5} required />
            </Field>
            <div className="form-row">
              <Field label="Тип контента">
                <select value={lessonType} onChange={(event) => setLessonType(event.target.value)}>
                  <option value="text">Текст</option>
                  <option value="article">Статья</option>
                  <option value="video">Видео</option>
                </select>
              </Field>
              <Field label="Длительность, мин">
                <input type="number" min={0} value={lessonDuration} onChange={(event) => setLessonDuration(event.target.value)} />
              </Field>
            </div>
            <Field label="Позиция">
              <input type="number" min={0} value={lessonPosition} onChange={(event) => setLessonPosition(event.target.value)} />
            </Field>
            <Field label="Вопрос после урока" hint="Необязательно">
              <input value={prompt} onChange={(event) => setPrompt(event.target.value)} placeholder="Какой ответ верный?" />
            </Field>
            <Field label="Варианты ответа" hint="Через запятую">
              <input value={options} onChange={(event) => setOptions(event.target.value)} placeholder="Вариант 1, Вариант 2, Вариант 3" />
            </Field>
            <Field label="Правильный ответ" hint="Должен совпадать с одним из вариантов">
              <input value={correct} onChange={(event) => setCorrect(event.target.value)} />
            </Field>
            {modules.length === 0 && (
              <InlineMessage kind="info">Сначала создайте модуль.</InlineMessage>
            )}
            {formError && <InlineMessage kind="error">{formError}</InlineMessage>}
            <div className="form-actions">
              <Button type="button" variant="ghost" onClick={() => setLessonOpen(false)}>Отмена</Button>
              <Button type="submit" loading={formLoading}>Добавить</Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}

function LessonLink({
  lesson,
  index,
  active,
  onClick,
}: {
  lesson: Lesson;
  index: number;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button type="button" className={`lesson-link ${active ? "lesson-link-active" : ""}`} onClick={onClick}>
      <span className="lesson-index">{index + 1}</span>
      <span>{lesson.title}</span>
      <small className="muted">{lesson.duration_minutes ?? 0} мин</small>
    </button>
  );
}

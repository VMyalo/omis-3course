import { useState, type FormEvent } from "react";
import { api } from "../../api/client";
import { useAuth } from "../../context/AuthContext";
import { useRequest } from "../../hooks/useRequest";
import type { CorrectAnswer, Question, QuestionPayload, Test, TestResult } from "../../types";
import { getErrorMessage, isRecord } from "../../utils";
import {
  Button,
  Card,
  Field,
  InlineMessage,
  Modal,
  Pill,
  StatusMessage,
} from "../ui";

interface QuestionDraft {
  type: "single_choice" | "text" | "matching";
  prompt: string;
  options: string;
  correct: string;
  points: string;
  topic: string;
}

const emptyDraft = (): QuestionDraft => ({
  type: "single_choice",
  prompt: "",
  options: "",
  correct: "",
  points: "1",
  topic: "",
});

function buildQuestionPayload(draft: QuestionDraft): QuestionPayload {
  const options = draft.options
    .split(",")
    .map((item) => item.trim())
    .filter(Boolean);

  let correctAnswer: CorrectAnswer = draft.correct;
  if (draft.type === "matching") {
    const mapping: Record<string, string> = {};
    draft.correct.split("\n").forEach((line) => {
      const separator = line.indexOf("|");
      if (separator === -1) return;
      const left = line.slice(0, separator).trim();
      const right = line.slice(separator + 1).trim();
      if (left && right) mapping[left] = right;
    });
    correctAnswer = mapping;
  }

  return {
    type: draft.type,
    prompt: draft.prompt,
    ...(options.length > 0 ? { options } : {}),
    correct_answer: correctAnswer,
    ...(draft.points ? { points: Number(draft.points) } : {}),
    ...(draft.topic.trim() ? { topic: draft.topic.trim() } : {}),
  };
}

/** Левые элементы для задания на сопоставление. */
function matchingLeftItems(question: Question): string[] {
  const lines = question.prompt
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
  if (lines.length > 1) return lines.slice(1);
  return question.options ?? [];
}

function matchingChoices(question: Question): string[] {
  const fromOptions = question.options ?? [];
  if (fromOptions.length > 0) return fromOptions;
  if (isRecord(question.correct_answer)) {
    return Object.values(question.correct_answer).filter((value): value is string => typeof value === "string");
  }
  return [];
}

export function TestsTab({ courseId, isTeacher }: { courseId: number; isTeacher: boolean }) {
  const { refresh } = useAuth();
  const tests = useRequest(() => api.courses.tests(courseId), [courseId]);
  const [activeTestId, setActiveTestId] = useState<number | null>(null);
  const [result, setResult] = useState<TestResult | null>(null);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<{ text: string; kind: "success" | "error" } | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [topic, setTopic] = useState("");
  const [passingScore, setPassingScore] = useState("");
  const [drafts, setDrafts] = useState<QuestionDraft[]>([emptyDraft()]);
  const [formError, setFormError] = useState<string | null>(null);
  const [formLoading, setFormLoading] = useState(false);

  const testDetail = useRequest<Test | null>(
    () => (activeTestId === null ? Promise.resolve(null) : api.tests.get(activeTestId)),
    [activeTestId],
  );

  const setAnswer = (questionId: number, value: unknown) => {
    setAnswers((prev) => ({ ...prev, [String(questionId)]: value }));
  };

  const setMatchingAnswer = (questionId: number, left: string, value: string) => {
    const key = String(questionId);
    const existing = answers[key];
    const mapping: Record<string, string> = isRecord(existing)
      ? Object.fromEntries(
          Object.entries(existing).filter((entry): entry is [string, string] => typeof entry[1] === "string"),
        )
      : {};
    setAnswer(questionId, { ...mapping, [left]: value });
  };

  const handleSubmitTest = async () => {
    if (activeTestId === null) return;
    setSubmitting(true);
    setMessage(null);
    try {
      const data = await api.tests.submit(activeTestId, answers);
      setResult(data);
      await refresh();
      setMessage({ text: `Тест отправлен. Результат: ${data.score} / ${data.max_score}`, kind: "success" });
    } catch (cause) {
      setMessage({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setSubmitting(false);
    }
  };

  const handleCreateTest = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    if (drafts.some((draft) => !draft.prompt.trim())) {
      setFormError("Заполните текст каждого вопроса");
      return;
    }
    setFormLoading(true);
    try {
      await api.courses.addTest(courseId, {
        title: title.trim(),
        topic: topic.trim(),
        ...(passingScore ? { passing_score: Number(passingScore) } : {}),
        questions: drafts.map(buildQuestionPayload),
      });
      setTitle("");
      setTopic("");
      setPassingScore("");
      setDrafts([emptyDraft()]);
      setCreateOpen(false);
      tests.reload();
      setMessage({ text: "Тест создан", kind: "success" });
    } catch (cause) {
      setFormError(getErrorMessage(cause));
    } finally {
      setFormLoading(false);
    }
  };

  const openTest = (id: number) => {
    setActiveTestId(id);
    setAnswers({});
    setResult(null);
    setMessage(null);
  };

  return (
    <div className="page-stack">
      {isTeacher && (
        <div className="button-row button-row-end">
          <Button small onClick={() => setCreateOpen(true)}>+ Создать тест</Button>
        </div>
      )}
      {message && <InlineMessage kind={message.kind}>{message.text}</InlineMessage>}

      <StatusMessage
        error={tests.error}
        loading={tests.loading}
        onRetry={tests.reload}
        empty={(tests.data ?? []).length === 0}
        emptyText="Тестов пока нет"
      />

      {(tests.data ?? []).length > 0 && !activeTestId && (
        <div className="card-grid">
          {(tests.data ?? []).map((test) => (
            <Card key={test.id} title={test.title} subtitle={test.topic}>
              <p className="muted small-text">Вопросов: {test.questions?.length ?? 0}</p>
              {test.passing_score !== undefined && (
                <p className="muted small-text">Порог сдачи: {test.passing_score}</p>
              )}
              <div className="button-row">
                <Button small onClick={() => openTest(test.id)}>
                  {isTeacher ? "Открыть" : "Пройти тест"}
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      {activeTestId !== null && (
        <>
          <div className="button-row button-row-between">
            <Button variant="ghost" small onClick={() => setActiveTestId(null)}>← К списку тестов</Button>
            {result && (
              <Button variant="secondary" small onClick={() => { setResult(null); setAnswers({}); }}>
                Пройти заново
              </Button>
            )}
          </div>

          <StatusMessage
            error={testDetail.error}
            loading={testDetail.loading}
            onRetry={testDetail.reload}
          />

          {testDetail.data && (
            <Card title={testDetail.data.title} subtitle={testDetail.data.topic}>
              {isTeacher && (
                <InlineMessage kind="info">
                  Режим преподавателя: правильные ответы в тесте не отображаются.
                </InlineMessage>
              )}
              <div className="question-list">
                {testDetail.data.questions.map((question, index) => (
                  <div key={question.id} className="question-card">
                    <div className="question-head">
                      <strong>{index + 1}. {question.prompt.split("\n")[0]}</strong>
                      <Pill>{question.points ?? 1} б.</Pill>
                    </div>

                    {question.type === "single_choice" && (
                      <div className="radio-stack">
                        {(question.options ?? []).map((option) => (
                          <label key={option} className="radio-option">
                            <input
                              type="radio"
                              name={`question-${question.id}`}
                              value={option}
                              checked={answers[String(question.id)] === option}
                              onChange={() => setAnswer(question.id, option)}
                              disabled={Boolean(result) || isTeacher}
                            />
                            <span>{option}</span>
                          </label>
                        ))}
                      </div>
                    )}

                    {question.type === "text" && (
                      <input
                        type="text"
                        value={typeof answers[String(question.id)] === "string" ? String(answers[String(question.id)]) : ""}
                        onChange={(event) => setAnswer(question.id, event.target.value)}
                        placeholder="Введите ответ"
                        disabled={Boolean(result) || isTeacher}
                      />
                    )}

                    {question.type === "matching" && (
                      <div className="matching-list">
                        {matchingLeftItems(question).map((left) => (
                          <div key={left} className="matching-row">
                            <span>{left}</span>
                            <select
                              value={
                                isRecord(answers[String(question.id)])
                                  ? String((answers[String(question.id)] as Record<string, unknown>)[left] ?? "")
                                  : ""
                              }
                              onChange={(event) => setMatchingAnswer(question.id, left, event.target.value)}
                              disabled={Boolean(result) || isTeacher}
                            >
                              <option value="">— выберите —</option>
                              {matchingChoices(question).map((choice) => (
                                <option key={choice} value={choice}>{choice}</option>
                              ))}
                            </select>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {result && (
                <div className="result-box result-test">
                  <Pill tone={result.passed ? "success" : "danger"}>
                    {result.passed ? "Тест сдан" : "Тест не сдан"}
                  </Pill>
                  <Pill tone="info">Результат: {result.score} / {result.max_score}</Pill>
                  <Pill tone="success">+{result.earned_xp} XP</Pill>
                  <div className="list-stack">
                    {result.per_question.map((item) => (
                      <div key={item.question_id} className="result-question">
                        <Pill tone={item.correct ? "success" : "danger"}>
                          {item.correct ? "✓" : "✕"}
                        </Pill>
                        <span>{item.prompt}</span>
                        <span className="muted small-text">{item.earned} / {item.max} б.</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {!isTeacher && !result && (
                <div className="form-actions">
                  <Button onClick={handleSubmitTest} loading={submitting}>Отправить тест</Button>
                </div>
              )}
            </Card>
          )}
        </>
      )}

      {createOpen && (
        <Modal title="Новый тест" onClose={() => setCreateOpen(false)}>
          <form onSubmit={handleCreateTest} className="form-stack">
            <div className="form-row">
              <Field label="Название">
                <input value={title} onChange={(event) => setTitle(event.target.value)} required />
              </Field>
              <Field label="Тема">
                <input value={topic} onChange={(event) => setTopic(event.target.value)} required />
              </Field>
            </div>
            <Field label="Порог сдачи" hint="Необязательно">
              <input type="number" value={passingScore} onChange={(event) => setPassingScore(event.target.value)} />
            </Field>

            <h3 className="subheading">Вопросы</h3>
            {drafts.map((draft, index) => (
              <div key={index} className="question-draft">
                <div className="draft-head">
                  <strong>Вопрос {index + 1}</strong>
                  {drafts.length > 1 && (
                    <Button
                      type="button"
                      variant="ghost"
                      small
                      onClick={() => setDrafts((prev) => prev.filter((_, i) => i !== index))}
                    >
                      Удалить
                    </Button>
                  )}
                </div>
                <Field label="Тип">
                  <select
                    value={draft.type}
                    onChange={(event) =>
                      setDrafts((prev) =>
                        prev.map((item, i) =>
                          i === index ? { ...item, type: event.target.value as QuestionDraft["type"] } : item,
                        ),
                      )
                    }
                  >
                    <option value="single_choice">Один верный ответ</option>
                    <option value="text">Текстовый ответ</option>
                    <option value="matching">Сопоставление</option>
                  </select>
                </Field>
                <Field label="Текст вопроса">
                  <textarea
                    value={draft.prompt}
                    onChange={(event) =>
                      setDrafts((prev) => prev.map((item, i) => i === index ? { ...item, prompt: event.target.value } : item))
                    }
                    rows={3}
                    required
                    placeholder={draft.type === "matching" ? "Инструкция\nЛевый элемент 1\nЛевый элемент 2" : "Сформулируйте вопрос"}
                  />
                </Field>
                {draft.type !== "text" && (
                  <Field
                    label={draft.type === "matching" ? "Варианты справа" : "Варианты ответа"}
                    hint="Через запятую"
                  >
                    <input
                      value={draft.options}
                      onChange={(event) =>
                        setDrafts((prev) => prev.map((item, i) => i === index ? { ...item, options: event.target.value } : item))
                      }
                      placeholder="Вариант 1, Вариант 2"
                    />
                  </Field>
                )}
                <Field
                  label="Правильный ответ"
                  hint={
                    draft.type === "matching"
                      ? "По одной паре на строку: левый|правый"
                      : draft.type === "single_choice"
                        ? "Должен совпадать с одним из вариантов"
                        : "Ожидаемый текстовый ответ"
                  }
                >
                  <textarea
                    value={draft.correct}
                    onChange={(event) =>
                      setDrafts((prev) => prev.map((item, i) => i === index ? { ...item, correct: event.target.value } : item))
                    }
                    rows={draft.type === "matching" ? 3 : 1}
                    required
                  />
                </Field>
                <div className="form-row">
                  <Field label="Баллы">
                    <input
                      type="number"
                      min={0}
                      value={draft.points}
                      onChange={(event) =>
                        setDrafts((prev) => prev.map((item, i) => i === index ? { ...item, points: event.target.value } : item))
                      }
                    />
                  </Field>
                  <Field label="Тема вопроса" hint="Необязательно">
                    <input
                      value={draft.topic}
                      onChange={(event) =>
                        setDrafts((prev) => prev.map((item, i) => i === index ? { ...item, topic: event.target.value } : item))
                      }
                    />
                  </Field>
                </div>
              </div>
            ))}
            <Button
              type="button"
              variant="secondary"
              small
              onClick={() => setDrafts((prev) => [...prev, emptyDraft()])}
            >
              + Добавить вопрос
            </Button>

            {formError && <InlineMessage kind="error">{formError}</InlineMessage>}
            <div className="form-actions">
              <Button type="button" variant="ghost" onClick={() => setCreateOpen(false)}>Отмена</Button>
              <Button type="submit" loading={formLoading}>Создать тест</Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}

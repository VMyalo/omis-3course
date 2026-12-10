import { useState, type FormEvent } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useRequest } from "../hooks/useRequest";
import type { Course } from "../types";
import {
  Button,
  Card,
  Field,
  InlineMessage,
  Modal,
  PageHeader,
  Pill,
  StatusMessage,
} from "../components/ui";
import { getErrorMessage } from "../utils";

export function Courses() {
  const { can } = useAuth();
  const isTeacher = can(["teacher"]);
  const isStudent = !isTeacher;
  const [searchParams, setSearchParams] = useSearchParams();

  const coursesRequest = useRequest(() => api.courses.list(), []);
  const enrolledRequest = useRequest<Course[]>(
    () => (isStudent ? api.courses.enrolled() : Promise.resolve([])),
    [isStudent],
  );

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [createOpen, setCreateOpen] = useState(searchParams.get("create") === "1");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [courseCategory, setCourseCategory] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [formLoading, setFormLoading] = useState(false);
  const [notice, setNotice] = useState<{ text: string; kind: "success" | "error" } | null>(null);
  const [enrollingId, setEnrollingId] = useState<number | null>(null);
  const [locallyEnrolled, setLocallyEnrolled] = useState<number[]>([]);

  const closeCreate = () => {
    setCreateOpen(false);
    if (searchParams.has("create")) {
      const next = new URLSearchParams(searchParams);
      next.delete("create");
      setSearchParams(next, { replace: true });
    }
  };

  const handleCreate = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    setFormLoading(true);
    try {
      await api.courses.create({
        title: title.trim(),
        description: description.trim(),
        ...(courseCategory.trim() ? { category: courseCategory.trim() } : {}),
      });
      setTitle("");
      setDescription("");
      setCourseCategory("");
      closeCreate();
      coursesRequest.reload();
      setNotice({ text: "Курс создан", kind: "success" });
    } catch (cause) {
      setFormError(getErrorMessage(cause));
    } finally {
      setFormLoading(false);
    }
  };

  const handleEnroll = async (courseId: number) => {
    setEnrollingId(courseId);
    setNotice(null);
    try {
      await api.courses.enroll(courseId);
      setLocallyEnrolled((prev) => [...prev, courseId]);
      setNotice({ text: "Вы записаны на курс", kind: "success" });
    } catch (cause) {
      setNotice({ text: getErrorMessage(cause), kind: "error" });
    } finally {
      setEnrollingId(null);
    }
  };

  const allCourses = coursesRequest.data ?? [];
  const categories = Array.from(
    new Set(allCourses.map((course) => course.category).filter((value): value is string => Boolean(value))),
  );
  const normalizedSearch = search.trim().toLocaleLowerCase("ru-RU");
  const visibleCourses = allCourses.filter((course) => {
    const matchesSearch =
      !normalizedSearch ||
      course.title.toLocaleLowerCase("ru-RU").includes(normalizedSearch) ||
      course.description.toLocaleLowerCase("ru-RU").includes(normalizedSearch);
    const matchesCategory = !category || course.category === category;
    return matchesSearch && matchesCategory;
  });

  const enrolledIds = new Set([
    ...(enrolledRequest.data ?? []).map((course) => course.id),
    ...locallyEnrolled,
  ]);

  return (
    <div className="page-stack">
      <PageHeader
        title="Курсы"
        subtitle={isTeacher ? "Создавайте курсы и управляйте содержанием" : "Выберите курс и начните обучение"}
        actions={
          isTeacher ? (
            <Button onClick={() => setCreateOpen(true)}>+ Создать курс</Button>
          ) : undefined
        }
      />

      {notice && <InlineMessage kind={notice.kind}>{notice.text}</InlineMessage>}

      <div className="filter-bar">
        <input
          type="search"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Поиск по названию или описанию"
          aria-label="Поиск курсов"
        />
        <select value={category} onChange={(event) => setCategory(event.target.value)} aria-label="Категория">
          <option value="">Все категории</option>
          {categories.map((item) => (
            <option key={item} value={item}>{item}</option>
          ))}
        </select>
      </div>

      <StatusMessage
        error={coursesRequest.error}
        loading={coursesRequest.loading}
        onRetry={coursesRequest.reload}
        empty={visibleCourses.length === 0 && !coursesRequest.loading}
        emptyText={allCourses.length === 0 ? "Курсов пока нет" : "Ничего не найдено"}
      />

      {visibleCourses.length > 0 && (
        <div className="course-grid">
          {visibleCourses.map((course) => {
            const enrolled = enrolledIds.has(course.id);
            return (
              <Card key={course.id} className="course-card">
                <div className="course-card-top">
                  {course.category ? <Pill tone="info">{course.category}</Pill> : <Pill>Курс</Pill>}
                  {enrolled && <Pill tone="success">Вы записаны</Pill>}
                </div>
                <h3>{course.title}</h3>
                <p className="muted course-description">{course.description}</p>
                <div className="course-card-footer">
                  <Link to={`/courses/${course.id}`} className="text-link">
                    Открыть курс →
                  </Link>
                  {isStudent && !enrolled && (
                    <Button small onClick={() => handleEnroll(course.id)} loading={enrollingId === course.id}>
                      Записаться
                    </Button>
                  )}
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {createOpen && (
        <Modal title="Новый курс" onClose={closeCreate}>
          <form onSubmit={handleCreate} className="form-stack">
            <Field label="Название">
              <input value={title} onChange={(event) => setTitle(event.target.value)} required placeholder="Основы программирования" />
            </Field>
            <Field label="Описание">
              <textarea
                value={description}
                onChange={(event) => setDescription(event.target.value)}
                rows={4}
                required
                placeholder="Чему научится студент"
              />
            </Field>
            <Field label="Категория" hint="Необязательно">
              <input value={courseCategory} onChange={(event) => setCourseCategory(event.target.value)} placeholder="IT, математика, языки..." />
            </Field>
            {formError && <InlineMessage kind="error">{formError}</InlineMessage>}
            <div className="form-actions">
              <Button type="button" variant="ghost" onClick={closeCreate}>Отмена</Button>
              <Button type="submit" loading={formLoading}>Создать</Button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
}

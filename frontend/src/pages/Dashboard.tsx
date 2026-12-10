import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import { Loader } from "../components/Loader";
import {
  Button,
  Card,
  PageHeader,
  Pill,
  ProgressBar,
  StatCard,
  StatusMessage,
} from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { useRequest } from "../hooks/useRequest";

const BADGE_ICONS: Record<string, string> = {
  footprints: "👣",
  clipboard: "📋",
  "life-buoy": "🛟",
  trophy: "🏆",
  star: "⭐",
};
import type { Assignment, Course, Submission } from "../types";
import { formatShortDate } from "../utils";

interface PendingItem {
  submission: Submission;
  assignment: Assignment;
  course: Course;
}

export function Dashboard() {
  const { user, can, refresh } = useAuth();
  const isAdmin = user?.role === "admin";
  const teacherView = can(["teacher"]);

  const coursesRequest = useRequest<Course[]>(
    () => (teacherView ? api.courses.list() : api.courses.enrolled()),
    [user?.id, teacherView],
  );
  const gamification = useRequest(() => api.gamification.me(), [user?.id]);
  const notifications = useRequest(() => api.notifications.list(), [user?.id]);

  const [pending, setPending] = useState<PendingItem[] | null>(null);
  const [pendingError, setPendingError] = useState<string | null>(null);

  // Подтягиваем XP после входа, чтобы данные в шапке были свежими.
  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    if (!teacherView) {
      setPending([]);
      return;
    }
    let active = true;
    setPending(null);
    setPendingError(null);

    (async () => {
      try {
        const allCourses = await api.courses.list();
        const own = isAdmin
          ? allCourses
          : allCourses.filter((course) => course.teacher_id === user?.id);

        const groups = await Promise.all(
          own.map(async (course) => {
            const assignments = await api.courses.assignments(course.id);
            const lists = await Promise.all(
              assignments.map(async (assignment) => {
                const submissions = await api.assignments.submissions(assignment.id);
                return submissions
                  .filter((submission) => submission.score === null)
                  .map((submission) => ({ submission, assignment, course }));
              }),
            );
            return lists.flat();
          }),
        );
        if (active) setPending(groups.flat());
      } catch (cause) {
        if (active) {
          setPendingError(cause instanceof Error ? cause.message : "Не удалось загрузить сдачи");
          setPending([]);
        }
      }
    })();

    return () => {
      active = false;
    };
  }, [teacherView, isAdmin, user?.id]);

  const courses = teacherView && !isAdmin
    ? coursesRequest.data?.filter((course) => course.teacher_id === user?.id) ?? []
    : coursesRequest.data ?? [];

  const unreadCount = notifications.data?.filter((item) => !item.is_read).length ?? 0;
  const recentNotifications = notifications.data?.slice(0, 5) ?? [];

  return (
    <div className="page-stack">
      <PageHeader
        title={`Привет, ${user?.full_name.split(" ")[0] ?? "друг"}!`}
        subtitle={teacherView ? "Ваш рабочий кабинет преподавателя" : "Продолжайте обучение — сегодня хороший день для новых знаний"}
        actions={teacherView ? <Link className="btn btn-primary" to="/courses?create=1">+ Создать курс</Link> : undefined}
      />

      <div className="stat-grid">
        <StatCard label="Ваш XP" value={gamification.data?.xp ?? user?.xp ?? 0} icon="✦" hint="Опыт за задания и тесты" />
        <StatCard label="Место в рейтинге" value={gamification.data?.rank ? `#${gamification.data.rank}` : "—"} icon="★" />
        <StatCard label={teacherView ? "Ваши курсы" : "Мои курсы"} value={courses.length} icon="▤" />
        <StatCard
          label={teacherView ? "Непроверенные сдачи" : "Непрочитанные уведомления"}
          value={teacherView ? pending?.length ?? "—" : unreadCount}
          icon={teacherView ? "✓" : "◌"}
        />
      </div>

      <div className="two-column">
        <div className="page-stack">
          <Card
            title={teacherView ? "Мои курсы" : "Мои курсы"}
            actions={<Link to="/courses" className="text-link">Все курсы →</Link>}
          >
            <StatusMessage
              error={coursesRequest.error}
              loading={coursesRequest.loading}
              onRetry={coursesRequest.reload}
              empty={courses.length === 0}
              emptyText={teacherView ? "Вы ещё не создали ни одного курса" : "Вы ещё не записаны на курс"}
            />
            {courses.length > 0 && (
              <div className="list-stack">
                {courses.slice(0, 5).map((course) => (
                  <Link key={course.id} to={`/courses/${course.id}`} className="list-item list-item-link">
                    <div className="list-item-main">
                      <strong>{course.title}</strong>
                      <span className="muted">{course.description}</span>
                    </div>
                    {course.category && <Pill>{course.category}</Pill>}
                  </Link>
                ))}
              </div>
            )}
          </Card>

          {teacherView ? (
            <Card title="Требуют проверки" subtitle="Сдачи без оценки">
              {pending === null ? (
                <Loader text="Ищем непроверенные работы..." />
              ) : pendingError ? (
                <StatusMessage error={pendingError} loading={false} />
              ) : pending.length === 0 ? (
                <StatusMessage error={null} loading={false} empty emptyText="Все работы проверены" />
              ) : (
                <div className="list-stack">
                  {pending.slice(0, 8).map((item) => (
                    <Link
                      key={item.submission.id}
                      to={`/courses/${item.course.id}?tab=assignments`}
                      className="list-item list-item-link"
                    >
                      <div className="list-item-main">
                        <strong>{item.assignment.title}</strong>
                        <span className="muted">
                          {item.course.title} · студент #{item.submission.student_id} · {formatShortDate(item.submission.submitted_at)}
                        </span>
                      </div>
                      <Pill tone="warning">Проверить</Pill>
                    </Link>
                  ))}
                </div>
              )}
            </Card>
          ) : (
            <Card title="Ваш прогресс">
              <StatusMessage
                error={gamification.error}
                loading={gamification.loading}
                onRetry={gamification.reload}
              />
              {gamification.data && (
                <div className="progress-block">
                  <ProgressBar
                    value={Math.min(100, (gamification.data.xp % 500) / 5)}
                    label="До следующего уровня"
                  />
                  <div className="badge-preview">
                    {gamification.data.badges.slice(0, 6).map((badge) => (
                      <span key={badge.id} className="badge-chip" title={badge.description}>
                        {BADGE_ICONS[badge.icon] ?? "🏅"} {badge.name}
                      </span>
                    ))}
                    {gamification.data.badges.length === 0 && (
                      <span className="muted">Зарабатывайте XP, чтобы открывать достижения.</span>
                    )}
                  </div>
                  <Link to="/badges" className="text-link">Все достижения →</Link>
                </div>
              )}
            </Card>
          )}
        </div>

        <div className="page-stack">
          <Card title="Уведомления" actions={<Link to="/notifications" className="text-link">Все →</Link>}>
            <StatusMessage
              error={notifications.error}
              loading={notifications.loading}
              onRetry={notifications.reload}
              empty={recentNotifications.length === 0}
              emptyText="Новых уведомлений нет"
            />
            {recentNotifications.length > 0 && (
              <div className="list-stack">
                {recentNotifications.map((item) => (
                  <div key={item.id} className={`list-item ${item.is_read ? "" : "list-item-unread"}`}>
                    <div className="list-item-main">
                      <strong>{item.title}</strong>
                      <span className="muted">{item.message}</span>
                      <small className="muted">{formatShortDate(item.created_at)}</small>
                    </div>
                    {!item.is_read && <Pill tone="info">Новое</Pill>}
                  </div>
                ))}
              </div>
            )}
          </Card>

          {teacherView && (
            <Card title="Быстрые действия">
              <div className="quick-actions">
                <Link to="/courses?create=1" className="quick-action">
                  <span>＋</span> Новый курс
                </Link>
                <Link to="/analytics" className="quick-action">
                  <span>◫</span> Аналитика
                </Link>
                <Link to="/leaderboard" className="quick-action">
                  <span>★</span> Рейтинг
                </Link>
              </div>
            </Card>
          )}

          <Card title="Полезно знать">
            <p className="muted">
              {teacherView
                ? "Создавайте модули и уроки, добавляйте тесты и задания — статистика по курсу появится в разделе «Аналитика»."
                : "Проходите уроки, сдавайте тесты и задания, чтобы получать XP и открывать новые достижения."}
            </p>
            <Button variant="secondary" small onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}>
              Наверх
            </Button>
          </Card>
        </div>
      </div>
    </div>
  );
}

import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { Loader } from "../components/Loader";
import { Button, Field, InlineMessage } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import type { RegisterPayload } from "../types";
import { getErrorMessage } from "../utils";

type SelectedRole = RegisterPayload["role"];

export function Register() {
  const { register, user, loading: authLoading } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [passwordConfirm, setPasswordConfirm] = useState("");
  const [role, setRole] = useState<SelectedRole>("student");
  const [group, setGroup] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (authLoading) {
    return (
      <div className="auth-page">
        <Loader text="Проверяем сессию..." />
      </div>
    );
  }

  if (user) {
    return <Navigate to="/dashboard" replace />;
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    if (password !== passwordConfirm) {
      setError("Пароли не совпадают");
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        role,
        ...(role === "student" && group.trim() ? { group: group.trim() } : {}),
      });
      navigate("/login", {
        replace: true,
        state: { registered: true, email: email.trim() },
      });
    } catch (cause) {
      setError(getErrorMessage(cause));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card auth-card-wide">
        <div className="auth-brand">
          <span className="brand-mark">O</span>
          <div>
            <h1>OMIS</h1>
            <p>Образовательная платформа</p>
          </div>
        </div>

        <h2 className="auth-title">Создать аккаунт</h2>
        <p className="muted auth-lead">Выберите роль и заполните данные.</p>

        <form onSubmit={handleSubmit} className="form-stack">
          <Field label="Я">
            <div className="role-switch">
              <button
                type="button"
                className={`role-option ${role === "student" ? "role-option-active" : ""}`}
                onClick={() => setRole("student")}
              >
                <span className="role-icon">🎓</span>
                <strong>Студент</strong>
                <small>Прохождение курсов и тестов</small>
              </button>
              <button
                type="button"
                className={`role-option ${role === "teacher" ? "role-option-active" : ""}`}
                onClick={() => setRole("teacher")}
              >
                <span className="role-icon">📚</span>
                <strong>Преподаватель</strong>
                <small>Создание курсов и аналитика</small>
              </button>
            </div>
          </Field>

          <Field label="ФИО">
            <input
              type="text"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              placeholder="Иванов Иван Иванович"
              autoComplete="name"
              required
            />
          </Field>
          <Field label="Электронная почта">
            <input
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="you@example.com"
              autoComplete="email"
              required
            />
          </Field>
          {role === "student" && (
            <Field label="Группа" hint="Необязательно. Используется в аналитике по группам.">
              <input
                type="text"
                value={group}
                onChange={(event) => setGroup(event.target.value)}
                placeholder="например, ИУ5-31Б"
              />
            </Field>
          )}
          <div className="form-row">
            <Field label="Пароль">
              <input
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="new-password"
                minLength={6}
                required
              />
            </Field>
            <Field label="Подтвердите пароль">
              <input
                type="password"
                value={passwordConfirm}
                onChange={(event) => setPasswordConfirm(event.target.value)}
                autoComplete="new-password"
                minLength={6}
                required
              />
            </Field>
          </div>

          {error && <InlineMessage kind="error">{error}</InlineMessage>}
          <Button type="submit" full loading={submitting}>
            Зарегистрироваться
          </Button>
        </form>

        <p className="auth-footer">
          Уже есть аккаунт? <Link to="/login">Войти</Link>
        </p>
      </div>
    </div>
  );
}

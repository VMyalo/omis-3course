import { useState, type FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Loader } from "../components/Loader";
import { Button, Field, InlineMessage } from "../components/ui";
import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../utils";

interface LoginState {
  from?: string;
  registered?: boolean;
  email?: string;
}

export function Login() {
  const { login, user, loading: authLoading } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const state = (location.state as LoginState | null) ?? {};

  const [username, setUsername] = useState(state.email ?? "");
  const [password, setPassword] = useState("");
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
    return <Navigate to={state.from ?? "/dashboard"} replace />;
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(username.trim(), password);
      navigate(state.from ?? "/dashboard", { replace: true });
    } catch (cause) {
      setError(getErrorMessage(cause));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          <span className="brand-mark">O</span>
          <div>
            <h1>OMIS</h1>
            <p>Образовательная платформа</p>
          </div>
        </div>

        <h2 className="auth-title">С возвращением</h2>
        <p className="muted auth-lead">Войдите, чтобы продолжить обучение.</p>

        {state.registered && (
          <InlineMessage kind="success">
            Регистрация завершена. Теперь войдите со своими данными.
          </InlineMessage>
        )}

        <form onSubmit={handleSubmit} className="form-stack">
          <Field label="Электронная почта или имя пользователя">
            <input
              type="text"
              autoComplete="username"
              value={username}
              onChange={(event) => setUsername(event.target.value)}
              placeholder="student@example.com"
              required
            />
          </Field>
          <Field label="Пароль">
            <input
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="••••••••"
              required
            />
          </Field>
          {error && <InlineMessage kind="error">{error}</InlineMessage>}
          <Button type="submit" full loading={submitting}>
            Войти
          </Button>
        </form>

        <p className="auth-footer">
          Нет аккаунта? <Link to="/register">Зарегистрироваться</Link>
        </p>
      </div>
    </div>
  );
}

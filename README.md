## Ссылка на диаграммы по которым эта штука проектировалась:

https://docs.google.com/document/d/12D_l4tCfoSAQ1hB8wWCPGZxgsxIaqP0gqmXmJDN53qQ/edit?tab=t.0#heading=h.yiuontphg924

# Интерактивная образовательная платформа (ОМИС, лабораторная 2)

Двухсервисное приложение: **FastAPI + SQLite** на бэкенде и **React + TypeScript** на фронтенде.
Реализованы основные сценарии из `refs/`: обучение студента, работа преподавателя и аналитика/отчёты.

## Запуск

```bash
# всё сразу: frontend на http://localhost:8080, API на http://localhost:8000
docker compose up --build

# только бэкенд (локально, Python 3.12); пакетный менеджер — uv
cd backend
uv sync --extra dev
uv run uvicorn app.main:app --reload

# только фронтенд (локально)
cd frontend
npm install
npm run dev                                   # http://localhost:5173, /api -> localhost:8000
```

Документация API: `http://localhost:8000/docs`. Проверка живой службы: `GET /health`.
Администратор создаётся автоматически из переменных `ADMIN_*` при старте приложения.

## Конфигурация

Все настройки читаются из `backend/.env` в единственный класс `Settings(BaseSettings)`;
значений по умолчанию в коде нет — шаблон лежит в `backend/.env.example`.

| Переменная | Назначение |
| --- | --- |
| `APP_NAME`, `DEBUG` | название и режим FastAPI |
| `SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | подпись и срок жизни JWT |
| `DATABASE_URL` | URL SQLAlchemy (в compose — `sqlite:////data/omis.db`) |
| `DB_ECHO` | логирование SQL |
| `PASSWORD_HASH_ITERATIONS` | число итераций PBKDF2 |
| `CORS_ORIGINS` | разрешённые origin через запятую |
| `ADMIN_EMAIL`, `ADMIN_FULL_NAME`, `ADMIN_PASSWORD` | bootstrap администратора |

## Архитектура бэкенда

```
app/
  config.py          Settings (pydantic-settings), без дефолтов в коде
  database.py        Database: engine, сессии, scope с commit/rollback
  models.py          ORM-модели SQLite
  schemas.py         DTO запросов/ответов
  security.py        PasswordHasher (PBKDF2), TokenManager (JWT), AuthGuard
  errors.py          доменные ошибки -> HTTP-коды
  repositories/      BaseRepository + репозитории агрегатов + UnitOfWork
  services/          бизнес-логика: auth, courses, learning, grading,
                     assignments, forum, gamification, analytics,
                     notifications; facade.py — единая точка входа
  api/deps.py        «человеческая» инъекция зависимостей через Depends
  api/routers/       HTTP-слой (без бизнес-логики)
  main.py            create_app(): ручная сборка объектов, CORS, error handlers
```

Внедрение зависимостей делается без DI-фреймворка: `create_app()` создаёт `Database`,
`get_facade()` открывает одну сессию/транзакцию на запрос и собирает `PlatformFacade`,
а тот в конструкторе создаёт сервисы и передаёт им репозитории/другие сервисы.
HTTP-слой знает только фасад. Роутеры не содержат правил предметной области.

## Возможности

- **Студент**: регистрация, курсы и запись, интерактивные уроки с выбором и учётой времени,
  тесты с тремя типами вопросов (автопроверка), сдача заданий с определением просрочки,
  форум, чат курса, XP/бейджи, рейтинг, уведомления.
- **Преподаватель**: создание курсов, модулей, уроков, тестов и заданий, просмотр и оценка
  работ с комментариями, напоминания о просрочках, аналитика курса и экспорт CSV/PDF.
- **Администратор**: те же права плюс аналитика по группам; создаётся из `.env`.
- **Аналитика** собирает время работы с уроками, ошибки по темам тестов и активность
  в форуме/чате; если доля ошибок по теме ≥ 30% попыток, отчёт содержит рекомендацию
  добавить разбор темы в расписание.

## Качество

```bash
cd backend
uv sync --extra dev              # lock-файл: uv.lock, Python 3.12
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest                    # unit + API-тесты, coverage >= 80% (сейчас ~96%)
cd ../frontend && npm run build  # проверка сборки
```

Покрытие считается по бизнес-логике (`app/services`, `app/repositories`), безопасности
(`app.security`) и слою зависимостей/авторизации (`app.api.deps`).

## Учетки

Преподаватель: ui-teacher@example.com / password123

Студент: ui-student@example.com / password123 (группа ИВ-7)

Администратор: admin@omis.local / admin12345
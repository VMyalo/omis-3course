"""Domain errors. The API layer maps them to HTTP responses."""


class DomainError(Exception):
    """Base class for all expected business errors."""

    status_code = 400
    code = "domain_error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.__class__.__doc__ or self.code
        super().__init__(self.message)


class EmailAlreadyExistsError(DomainError):
    """A user with this e-mail already exists."""

    status_code = 409
    code = "email_already_exists"


class InvalidCredentialsError(DomainError):
    """Неверный email или пароль."""

    status_code = 401
    code = "invalid_credentials"


class ForbiddenError(DomainError):
    """Недостаточно прав для этого действия."""

    status_code = 403
    code = "forbidden"


class NotFoundError(DomainError):
    """Запрашиваемый ресурс не найден."""

    status_code = 404
    code = "not_found"


class AlreadyEnrolledError(DomainError):
    """Студент уже записан на этот курс."""

    status_code = 409
    code = "already_enrolled"


class AlreadyExistsError(DomainError):
    """Запись уже существует."""

    status_code = 409
    code = "already_exists"


class AlreadyGradedError(DomainError):
    """Работа уже оценена."""

    status_code = 409
    code = "already_graded"


class InvalidAnswerError(DomainError):
    """Формат ответа не соответствует типу вопроса."""

    status_code = 422
    code = "invalid_answer"


class InvalidGradeError(DomainError):
    """Оценка выходит за допустимый диапазон."""

    status_code = 422
    code = "invalid_grade"


class ReportUnavailableError(DomainError):
    """Недостаточно данных для формирования отчёта."""

    status_code = 404
    code = "report_unavailable"

"""Authentication and user registration business logic."""

from app.config import Settings
from app.errors import EmailAlreadyExistsError, InvalidCredentialsError
from app.models import User
from app.repositories.unit_of_work import UnitOfWork
from app.schemas import RegisterIn
from app.security import PasswordHasher, TokenManager


class AuthService:
    """Owns registration, credential verification and token issuance."""

    def __init__(
        self,
        uow: UnitOfWork,
        hasher: PasswordHasher,
        tokens: TokenManager,
        settings: Settings,
    ) -> None:
        self.uow = uow
        self.hasher = hasher
        self.tokens = tokens
        self.settings = settings

    def register(self, data: RegisterIn) -> User:
        email = data.email.strip().lower()
        if self.uow.users.email_exists(email):
            raise EmailAlreadyExistsError()
        user = User(
            email=email,
            full_name=data.full_name.strip(),
            hashed_password=self.hasher.hash(data.password),
            role=data.role,
            group=data.group.strip() if data.group else None,
        )
        return self.uow.users.add(user)

    def authenticate(self, email: str, password: str) -> User:
        user = self.uow.users.get_by_email(email.strip().lower())
        if user is None or not self.hasher.verify(password, user.hashed_password):
            raise InvalidCredentialsError()
        return user

    def issue_token(self, user: User) -> str:
        return self.tokens.create(user.id, user.role)

    def current_by_id(self, user_id: int) -> User | None:
        return self.uow.users.get(user_id)

    def bootstrap_admin(self) -> User:
        """Create the administrator described by the environment, once."""
        email = self.settings.admin_email.strip().lower()
        existing = self.uow.users.get_by_email(email)
        if existing is not None:
            return existing
        return self.uow.users.add(
            User(
                email=email,
                full_name=self.settings.admin_full_name,
                hashed_password=self.hasher.hash(self.settings.admin_password),
                role="admin",
                xp=0,
            )
        )

"""Password hashing and JWT handling (no third-party DI / auth framework)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import pbkdf2_hmac
from hmac import compare_digest
from secrets import token_bytes

from jose import JWTError, jwt

from app.config import Settings
from app.errors import InvalidCredentialsError
from app.models import User


@dataclass(frozen=True)
class TokenData:
    """Identity extracted from a verified access token."""

    user_id: int
    role: str


class PasswordHasher:
    """PBKDF2-HMAC-SHA256 hashing with a per-password random salt."""

    ALGORITHM = "pbkdf2_sha256"

    def __init__(self, iterations: int) -> None:
        self.iterations = iterations

    def hash(self, password: str) -> str:
        salt = token_bytes(16)
        digest = pbkdf2_hmac("sha256", password.encode("utf-8"), salt, self.iterations)
        return f"{self.ALGORITHM}${self.iterations}${salt.hex()}${digest.hex()}"

    def verify(self, password: str, encoded: str) -> bool:
        try:
            algorithm, iterations, salt_hex, digest_hex = encoded.split("$")
            if algorithm != self.ALGORITHM:
                return False
            candidate = pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes.fromhex(salt_hex),
                int(iterations),
            )
            return compare_digest(candidate.hex(), digest_hex)
        except (ValueError, TypeError):
            return False


class TokenManager:
    """Creates and verifies short-lived bearer tokens."""

    def __init__(self, settings: Settings) -> None:
        self._secret = settings.secret_key
        self._algorithm = settings.jwt_algorithm
        self._expires_in = timedelta(minutes=settings.access_token_expire_minutes)

    def create(self, user_id: int, role: str) -> str:
        payload = {
            "sub": str(user_id),
            "role": role,
            "exp": datetime.now(UTC) + self._expires_in,
            "iat": datetime.now(UTC),
        }
        return jwt.encode(payload, self._secret, algorithm=self._algorithm)

    def decode(self, token: str) -> TokenData:
        try:
            payload = jwt.decode(token, self._secret, algorithms=[self._algorithm])
            user_id = int(payload["sub"])
            role = str(payload["role"])
        except (JWTError, KeyError, ValueError, TypeError) as exc:
            raise InvalidCredentialsError() from exc
        return TokenData(user_id=user_id, role=role)


class AuthGuard:
    """Verifies a token and loads the corresponding user."""

    def __init__(
        self,
        token_manager: TokenManager,
        user_lookup: Callable[[int], User | None],
    ) -> None:
        self._tokens = token_manager
        self._user_lookup = user_lookup

    def current_user(self, token: str) -> User:
        data = self._tokens.decode(token)
        user = self._user_lookup(data.user_id)
        if user is None:
            raise InvalidCredentialsError()
        return user

"""M2 domain services: auth, profiles and cache boundaries."""

from __future__ import annotations

from schemas import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    StudentProfile,
    TokenResponse,
    UserResponse,
)

from .config import Settings
from .models import UserRecord
from .repositories import DuplicateUserError, ProfileRepository, UserRepository
from .security import create_access_token, hash_password, verify_password


class AuthenticationError(Exception):
    pass


class AuthService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def register(self, request: RegisterRequest, user_repo: UserRepository) -> TokenResponse:
        try:
            user = user_repo.create(request.email.lower(), hash_password(request.password))
        except DuplicateUserError as exc:
            raise AuthenticationError("email is already registered") from exc
        return self._token_response(user)

    def login(self, request: LoginRequest, user_repo: UserRepository) -> TokenResponse:
        user = user_repo.get_by_email(request.email.lower())
        if user is None or not verify_password(request.password, user.password_hash):
            raise AuthenticationError("invalid email or password")
        return self._token_response(user)

    def _token_response(self, user: UserRecord) -> TokenResponse:
        token = create_access_token(
            user_id=user.id,
            email=user.email,
            secret=self.settings.jwt_secret,
            minutes=self.settings.access_token_minutes,
        )
        return TokenResponse(
            access_token=token,
            user=UserResponse(user_id=user.id, email=user.email, created_at=user.created_at),
        )


class ProfileService:
    @staticmethod
    def get(user_id: str, profiles: ProfileRepository) -> StudentProfile | None:
        record = profiles.get(user_id)
        return None if record is None else profiles.to_schema(record)

    @staticmethod
    def update(
        user_id: str, request: ProfileUpdateRequest, profiles: ProfileRepository
    ) -> StudentProfile:
        return profiles.to_schema(profiles.save(user_id, request))

"""M2 HTTP adapter for auth, profile persistence and cache metrics."""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from schemas import (
    HealthResponse,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    StudentProfile,
    TokenResponse,
)

from .cache import InMemoryCache, RedisCache, VersionedCache
from .config import Settings
from .db import build_engine, build_session_factory, check_database, init_database
from .models import UserRecord
from .repositories import ProfileRepository, UserRepository
from .security import decode_access_token
from .service import AuthenticationError, AuthService, ProfileService

bearer = HTTPBearer(auto_error=False)


def create_app(
    settings: Settings | None = None,
    *,
    session_factory: sessionmaker[Session] | None = None,
    cache: VersionedCache | None = None,
) -> FastAPI:
    runtime = settings or Settings.from_env()
    if session_factory is None:
        engine = build_engine(runtime.database_url)
        init_database(engine)
        session_factory = build_session_factory(engine)
    if cache is None:
        backend = (
            RedisCache(runtime.redis_url)
            if runtime.environment not in {"development", "test"}
            else InMemoryCache()
        )
        cache = VersionedCache(backend)

    app = FastAPI(title="Idea Validator Profile Service", version=runtime.service_version)
    app.state.settings = runtime
    app.state.session_factory = session_factory
    app.state.cache = cache
    auth = AuthService(runtime)
    app.state.auth = auth

    def db_session() -> Generator[Session, None, None]:
        with session_factory() as session:
            yield session

    def current_user(
        credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008
    ) -> UserRecord:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="authentication required",
            )
        try:
            claims = decode_access_token(credentials.credentials, runtime.jwt_secret)
            user_id = claims.get("sub")
        except Exception as exc:  # JWT library exposes several invalid-token exceptions.
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token"
            ) from exc
        with session_factory() as session:
            user = UserRepository(session).get(str(user_id))
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="user not found")
        return user

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(service="profile", status="ok", version=runtime.service_version)

    @app.get("/ready", response_model=HealthResponse)
    def ready() -> HealthResponse:
        try:
            with session_factory() as session:
                check_database(session)
            if not cache.backend.ping():
                raise RuntimeError("cache ping failed")
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="dependencies not ready",
            ) from exc
        return HealthResponse(service="profile", status="ready", version=runtime.service_version)

    @app.post("/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
    def register(
        request: RegisterRequest,
        session: Session = Depends(db_session),  # noqa: B008
    ) -> TokenResponse:
        try:
            return auth.register(request, UserRepository(session))
        except AuthenticationError as exc:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    @app.post("/auth/login", response_model=TokenResponse)
    def login(
        request: LoginRequest,
        session: Session = Depends(db_session),  # noqa: B008
    ) -> TokenResponse:
        try:
            return auth.login(request, UserRepository(session))
        except AuthenticationError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    @app.get("/profile", response_model=StudentProfile)
    def get_profile(user: UserRecord = Depends(current_user)) -> StudentProfile:  # noqa: B008
        with session_factory() as session:
            profile = ProfileService.get(user.id, ProfileRepository(session))
        if profile is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="profile not found")
        return profile

    @app.put("/profile", response_model=StudentProfile)
    def update_profile(
        request: ProfileUpdateRequest,
        user: UserRecord = Depends(current_user),  # noqa: B008
    ) -> StudentProfile:
        with session_factory() as session:
            return ProfileService.update(user.id, request, ProfileRepository(session))

    @app.get("/metrics")
    def metrics() -> dict[str, int | str]:
        return {"service": "profile", **cache.metrics()}

    return app


app = create_app()

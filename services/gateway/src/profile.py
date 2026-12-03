"""Gateway adapter for the Hanan-owned profile/auth service boundary."""

from __future__ import annotations

import json
import os
from typing import NoReturn, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from schemas import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    StudentProfile,
    TokenResponse,
)


class ProfileGatewayError(RuntimeError):
    """Raised when the configured profile service cannot satisfy a request."""

    def __init__(self, message: str, *, status_code: int = 503) -> None:
        super().__init__(message)
        self.status_code = status_code


class ProfileClient(Protocol):
    def register(self, request: RegisterRequest) -> TokenResponse: ...

    def login(self, request: LoginRequest) -> TokenResponse: ...

    def get_profile(self, token: str) -> StudentProfile: ...

    def update_profile(self, token: str, request: ProfileUpdateRequest) -> StudentProfile: ...


class UnconfiguredProfileClient:
    """Safe default that keeps auth unavailable rather than storing credentials in the gateway."""

    def _raise(self) -> NoReturn:
        raise ProfileGatewayError("profile service is not configured")

    def register(self, request: RegisterRequest) -> TokenResponse:
        del request
        self._raise()

    def login(self, request: LoginRequest) -> TokenResponse:
        del request
        self._raise()

    def get_profile(self, token: str) -> StudentProfile:
        del token
        self._raise()

    def update_profile(self, token: str, request: ProfileUpdateRequest) -> StudentProfile:
        del token, request
        self._raise()


class HTTPProfileClient:
    """Standard-library client for the profile service's public contract."""

    def __init__(self, base_url: str, *, timeout_seconds: float = 5.0) -> None:
        normalized = base_url.rstrip("/")
        if not normalized:
            raise ValueError("profile base URL must not be blank")
        self.base_url = normalized
        self.timeout_seconds = timeout_seconds

    def register(self, request: RegisterRequest) -> TokenResponse:
        return TokenResponse.model_validate(self._request("/auth/register", "POST", request))

    def login(self, request: LoginRequest) -> TokenResponse:
        return TokenResponse.model_validate(self._request("/auth/login", "POST", request))

    def get_profile(self, token: str) -> StudentProfile:
        return StudentProfile.model_validate(self._request("/profile", "GET", token=token))

    def update_profile(self, token: str, request: ProfileUpdateRequest) -> StudentProfile:
        return StudentProfile.model_validate(
            self._request("/profile", "PUT", request, token=token)
        )

    def _request(
        self,
        path: str,
        method: str,
        payload: RegisterRequest | LoginRequest | ProfileUpdateRequest | None = None,
        *,
        token: str | None = None,
    ) -> object:
        body = None
        headers = {"accept": "application/json"}
        if payload is not None:
            body = payload.model_dump_json().encode("utf-8")
            headers["content-type"] = "application/json"
        if token is not None:
            headers["authorization"] = f"Bearer {token}"
        request = Request(f"{self.base_url}{path}", data=body, headers=headers, method=method)
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            raise ProfileGatewayError(
                "profile service rejected the request", status_code=exc.code
            ) from exc
        except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            raise ProfileGatewayError("profile service is unavailable") from exc


def default_profile_client() -> ProfileClient:
    base_url = os.getenv("PROFILE_URL", "").strip()
    return HTTPProfileClient(base_url) if base_url else UnconfiguredProfileClient()


__all__ = [
    "HTTPProfileClient",
    "ProfileClient",
    "ProfileGatewayError",
    "UnconfiguredProfileClient",
    "default_profile_client",
]

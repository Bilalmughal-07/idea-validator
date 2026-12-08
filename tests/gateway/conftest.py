import pytest

from services.gateway.src import main
from services.gateway.src.rate_limit import WriteRateLimit


@pytest.fixture(autouse=True)
def fresh_gateway_rate_window(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "write_rate_limit", WriteRateLimit())

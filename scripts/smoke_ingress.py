"""Verify the UI and API via the staging Ingress, from inside its cluster."""

from __future__ import annotations

import json
import os
from urllib.request import urlopen


def main() -> None:
    base = os.getenv(
        "IV_STAGING_INGRESS_URL", "http://traefik.idea-validator-ingress.svc.cluster.local:8000",
    ).rstrip("/")
    with urlopen(f"{base}/", timeout=15) as response:  # noqa: S310 - staging ingress check
        ui = response.read().decode("utf-8")
        if response.status != 200 or "Idea Validator" not in ui:
            raise RuntimeError("Ingress did not serve the application UI")
    with urlopen(f"{base}/api/ready", timeout=15) as response:  # noqa: S310 - staging ingress check
        api = json.load(response)
        if response.status != 200 or api.get("service") != "gateway":
            raise RuntimeError("Ingress did not route /api to the application gateway")
    print(json.dumps({"ui_status": 200, "api_ready": api, "passed": True}, sort_keys=True))


if __name__ == "__main__":
    main()

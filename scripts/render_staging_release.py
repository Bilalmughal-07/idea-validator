"""Render the exact commit images used by a Jenkins staging release."""

from __future__ import annotations

import argparse
import re
from collections.abc import Iterable
from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]

from scripts.verify_delivery import REQUIRED_SERVICES
from scripts.verify_rollout_policy import APPLICATIONS, load_manifests


def render_release(
    manifests: Iterable[dict[str, Any]], registry: str, commit: str,
    *, with_m10: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    if not re.fullmatch(r"[a-z0-9.-]+(?::[0-9]+)?(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*)+", registry):
        raise ValueError("A registry host and repository prefix are required.")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("A full Git commit SHA is required.")

    expected_images = {f"idea-validator-{service}:ci": service for service in REQUIRED_SERVICES}
    platform = []
    deployments = []
    schedules = []
    seen_services = set()
    for manifest in manifests:
        document = deepcopy(manifest)
        kind = document["kind"]
        name = document["metadata"]["name"]
        if with_m10 and kind == "ConfigMap" and name == "idea-validator-config":
            document["data"]["SCORING_TIMEOUT_SECONDS"] = "150"
            document["data"]["PIPELINE_TIMEOUT_SECONDS"] = "480"
            document["data"]["ORCHESTRATION_TIMEOUT_SECONDS"] = "510"
        if kind == "Secret":
            continue
        if kind == "Deployment" and name in APPLICATIONS:
            spec = document["spec"]["template"]["spec"]
            if with_m10 and name == "scoring":
                # A small kind node cannot schedule two full model pods during a rollout.
                document["spec"]["strategy"]["rollingUpdate"] = {
                    "maxSurge": 0, "maxUnavailable": 1,
                }
            deployments.append(document)
        elif kind == "CronJob":
            document["spec"]["suspend"] = False
            spec = document["spec"]["jobTemplate"]["spec"]["template"]["spec"]
            schedules.append(document)
        else:
            platform.append(document)
            continue
        for container in [*spec.get("initContainers", []), *spec["containers"]]:
            image = container["image"]
            if image not in expected_images:
                raise ValueError(f"Unexpected application image {image!r} for {name}.")
            service = expected_images[image]
            if kind == "Deployment" and service != name:
                raise ValueError(f"Deployment {name!r} must have its own application image.")
            container["image"] = f"{registry}/{service}:{commit}"
            if with_m10 and kind == "Deployment" and name == "scoring":
                container["resources"] = {
                    "requests": {"cpu": "1000m", "memory": "2Gi"},
                    "limits": {"cpu": "3", "memory": "3400Mi"},
                }
                container.setdefault("env", []).extend((
                    {"name": "M10_MODEL_PATH", "value": "/models/merged"},
                    {"name": "M10_REQUIRE_PRIMARY", "value": "1"},
                ))
            if kind == "Deployment":
                seen_services.add(service)

    deployment_names = {document["metadata"]["name"] for document in deployments}
    if seen_services != REQUIRED_SERVICES or deployment_names != APPLICATIONS:
        raise ValueError("Staging release must include every application deployment.")
    if {d["metadata"]["name"] for d in schedules} != {"collection-refresh", "retrieval-evaluation"}:
        raise ValueError("Staging release must include the collection and retrieval schedules.")
    platform.sort(key=lambda document: document["kind"] != "Namespace")
    return platform, deployments, schedules


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--suspend-schedules", action="store_true")
    parser.add_argument("--with-m10", action="store_true")
    args = parser.parse_args()
    try:
        release = render_release(
            load_manifests(), args.registry, args.commit, with_m10=args.with_m10,
        )
        if args.suspend_schedules:
            for schedule in release[2]:
                schedule["spec"]["suspend"] = True
    except ValueError as exc:
        parser.error(str(exc))
    args.output.mkdir(parents=True, exist_ok=True)
    for name, documents in zip(("platform", "deployments", "schedules"), release, strict=True):
        (args.output / f"{name}.yaml").write_text(yaml.safe_dump_all(documents), encoding="utf-8")
    names = [document["metadata"]["name"] for document in release[1]]
    (args.output / "deployments.txt").write_text(
        "\n".join(names) + "\n", encoding="utf-8", newline="\n",
    )


if __name__ == "__main__":
    main()

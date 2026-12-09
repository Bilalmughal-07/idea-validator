import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from scripts.deploy_staging_release import StagingCluster, deploy
from scripts.render_staging_release import render_release
from scripts.verify_delivery import REQUIRED_SERVICES
from scripts.verify_rollout_policy import load_manifests

REGISTRY = "registry.example.test:5000/idea-validator"
COMMIT = "a" * 40


def test_render_deployments_and_schedules_with_the_published_sha() -> None:
    source = load_manifests()
    platform, deployments, schedules = render_release(source, REGISTRY, COMMIT)
    images = {
        document["metadata"]["name"]: document["spec"]["template"]["spec"]["containers"][0]["image"]
        for document in deployments
    }
    for service in REQUIRED_SERVICES:
        assert images[service] == f"{REGISTRY}/{service}:{COMMIT}"
    assert len(set(images.values())) == len(images)
    collection, retrieval = (
        schedule["spec"]["jobTemplate"]["spec"]["template"]["spec"] for schedule in schedules
    )
    assert collection["initContainers"][0]["image"] == images["collection"]
    assert collection["containers"][0]["image"] == images["retrieval"]
    assert retrieval["containers"][0]["image"] == images["retrieval"]
    assert platform[0]["kind"] == "Namespace"
    assert all(document["kind"] != "Secret" for document in platform)
    assert any(document["kind"] == "Secret" for document in source)


def test_render_model_release_replaces_one_scorer_without_a_surge() -> None:
    config, deployments, _ = render_release(load_manifests(), REGISTRY, COMMIT, with_m10=True)
    scorer = next(item for item in deployments if item["metadata"]["name"] == "scoring")
    assert scorer["spec"]["strategy"]["rollingUpdate"] == {"maxSurge": 0, "maxUnavailable": 1}
    container = scorer["spec"]["template"]["spec"]["containers"][0]
    serving_env = {item["name"]: item.get("value") for item in container["env"]}
    assert serving_env["M10_MODEL_PATH"] == "/models/merged"
    assert serving_env["M10_REQUIRE_PRIMARY"] == "1"
    config_map = next(item for item in config if item["kind"] == "ConfigMap")
    assert config_map["data"]["SCORING_TIMEOUT_SECONDS"] == "150"


def test_reject_unpublished_application_images() -> None:
    source = load_manifests()
    gateway = next(
        item for item in source
        if item["kind"] == "Deployment" and item["metadata"]["name"] == "gateway"
    )
    gateway["spec"]["template"]["spec"]["containers"][0]["image"] = "gateway:latest"
    with pytest.raises(ValueError, match="Unexpected application image"):
        render_release(source, REGISTRY, COMMIT)


def test_failed_smoke_rolls_back_before_enabling_schedules(tmp_path: Path) -> None:
    (tmp_path / "deployments.txt").write_text("gateway\ntool-gateway\n", encoding="utf-8")
    cluster = Mock(spec=StagingCluster)
    cluster.context = "kind-staging"
    cluster.snapshot_schedules.return_value = {}
    previous = {"gateway": "3", "tool-gateway": None}
    cluster.revisions.return_value = previous

    def fail_smoke(*args: str, **_kwargs: str) -> None:
        if args[:3] == ("exec", "-i", "deployment/gateway"):
            raise subprocess.CalledProcessError(1, args)

    cluster.run.side_effect = fail_smoke
    with pytest.raises(subprocess.CalledProcessError):
        deploy(cluster, tmp_path, "developer tools")

    cluster.rollback.assert_called_once_with(previous)
    applied_paths = [call.args[0] for call in cluster.apply.call_args_list]
    assert tmp_path / "schedules.yaml" not in applied_paths

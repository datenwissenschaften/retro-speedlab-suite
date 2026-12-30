from pathlib import Path

DEPLOY = Path(__file__).parents[2] / "deploy"
NODE_STAGE = "FROM node:"
GITLEAKS_STAGE = " AS gitleaks\n"


def dockerfile(app: str) -> str:
    return (DEPLOY / app / "Dockerfile").read_text(encoding="utf-8")


def node_pin(app: str) -> str:
    return next(line for line in dockerfile(app).splitlines() if line.startswith(NODE_STAGE))


def gitleaks_stage(app: str) -> str:
    before, after = dockerfile(app).split(GITLEAKS_STAGE)
    return before.splitlines()[-1] + GITLEAKS_STAGE + after.split("\n\n")[0]


# Debian's nodejs bundles an old undici with critical CVEs that Debian leaves unfixed
def test_the_runner_takes_node_from_the_maintainers_pinned_image() -> None:
    assert " nodejs " not in dockerfile("runner")
    assert node_pin("runner") == node_pin("maintainer")


# the published gitleaks image is built with an old Go and old libraries whose CVEs only a rebuild fixes
def test_the_runner_and_the_maintainer_build_the_same_gitleaks_from_pinned_source() -> None:
    assert "ghcr.io/gitleaks/" not in dockerfile("runner") + dockerfile("maintainer")
    assert "ADD --checksum=sha256:" in gitleaks_stage("runner")
    assert gitleaks_stage("runner") == gitleaks_stage("maintainer")

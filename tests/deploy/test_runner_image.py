from pathlib import Path

DEPLOY = Path(__file__).parents[2] / "deploy"
NODE_STAGE = "FROM node:"


def dockerfile(app: str) -> str:
    return (DEPLOY / app / "Dockerfile").read_text(encoding="utf-8")


def node_pin(app: str) -> str:
    return next(line for line in dockerfile(app).splitlines() if line.startswith(NODE_STAGE))


# Debian's nodejs bundles an old undici with critical CVEs that Debian leaves unfixed
def test_the_runner_takes_node_from_the_maintainers_pinned_image() -> None:
    assert " nodejs " not in dockerfile("runner")
    assert node_pin("runner") == node_pin("maintainer")

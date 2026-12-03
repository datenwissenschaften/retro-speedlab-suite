import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from retrospeedlab.backend.config import OPS_SIGNING_KEY
from retrospeedlab.backend.database import Base, engine
from retrospeedlab.backend.main import app
from retrospeedlab.backend.maintainer import ops
from retrospeedlab.backend.tech_stack.maintainer import read_maintainer_analytics

UPLOAD = {"X-API-Key": "upload-key"}
GATE_KEY = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(OPS_SIGNING_KEY)).public_key().public_bytes_raw()
GATE_SECONDS = 900
RUN = {"finished_at": "2026-10-30T21:00:00Z", "pull_requests": 1, "resolved_issues": 3}

client = TestClient(app)


def test_maintainer_runs_add_up_on_the_tech_stack() -> None:
    Base.metadata.create_all(engine)

    client.put("/maintainer/runs/2026-10-30T2015", json=RUN, headers=UPLOAD)
    client.put("/maintainer/runs/2026-10-30T2015", json=RUN, headers=UPLOAD)
    client.put("/maintainer/runs/2026-10-30T2215", json={**RUN, "pull_requests": 0}, headers=UPLOAD)
    with Session(engine) as session:
        analytics = read_maintainer_analytics(session)

    assert (analytics.runs, analytics.pull_requests, analytics.resolved_issues) == (2, 1, 6)


def test_only_the_maintainer_may_report_a_run() -> None:
    assert client.put("/maintainer/runs/2026-10-30T2015", json=RUN, headers={"X-API-Key": "wrong"}).status_code == 401


def test_only_a_commit_prefix_reaches_github() -> None:
    with pytest.raises(ValueError, match="not a commit"):
        ops.merged_table("main...evil")


PROPOSAL = {"id": "0a1b2c3d", "host": "main", "words": ["vacuum-journal", "500M"]}


def test_only_the_steward_proposes_and_an_odd_step_is_refused() -> None:
    Base.metadata.create_all(engine)
    assert client.post("/maintainer/ops-proposals", json=PROPOSAL, headers={"X-API-Key": "wrong"}).status_code == 401
    for words in (["vacuum-journal", "500M; id"], ["$(id)"], []):
        odd = {**PROPOSAL, "id": "1b2c3d4e", "words": words}
        assert client.post("/maintainer/ops-proposals", json=odd, headers=UPLOAD).status_code == 422

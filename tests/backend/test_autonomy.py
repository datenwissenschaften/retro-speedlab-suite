import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.autonomy.switch import AutonomySwitch, paused, set_up_switch
from retrospeedlab.backend.database import engine
from retrospeedlab.backend.main import app


@pytest.fixture(autouse=True)
def no_switch() -> None:
    with Session(engine) as session:
        session.execute(delete(AutonomySwitch))
        session.commit()


def test_the_switch_is_set_up_once_and_starts_running() -> None:
    with Session(engine) as session:
        set_up_switch(session)
        session.get_one(AutonomySwitch, 1).paused = True
        session.commit()
        set_up_switch(session)

        assert paused(session)


def test_an_unset_switch_fails_loudly() -> None:
    with Session(engine) as session, pytest.raises(LookupError, match="switch"):
        paused(session)


def test_the_maintainer_reads_the_switch_with_its_key() -> None:
    with Session(engine) as session:
        set_up_switch(session)
    client = TestClient(app)

    assert client.get("/autonomy/switch", headers={"X-API-Key": "upload-key"}).json() == {"paused": False}
    assert client.get("/autonomy/switch", headers={"X-API-Key": "wrong"}).status_code == 401

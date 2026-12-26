import pytest

from retrospeedlab.runner.settings import KAFKA_BOOTSTRAP, TEMPO_OTLP

KAFKA = "kura.test:9094"
TEMPO = "http://kura.test:4318"


@pytest.fixture(autouse=True)
def kura_addresses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(KAFKA_BOOTSTRAP, KAFKA)
    monkeypatch.setenv(TEMPO_OTLP, TEMPO)

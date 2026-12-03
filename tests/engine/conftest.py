import sys

import pytest

CABINET = "cabinet"


@pytest.fixture(autouse=True)
def fresh_cabinet_package(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [name for name in sys.modules if name.partition(".")[0] == CABINET]:
        monkeypatch.delitem(sys.modules, name)

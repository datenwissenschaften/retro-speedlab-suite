from pathlib import Path

SETUP = Path(__file__).parents[2] / "deploy" / "maintainer" / "setup.sh"


def test_the_maintainer_cannot_swap_kura_into_a_stall() -> None:
    assert 'dokku resource:limit --memory 6144m --memory-swap 6144m "${APP}"' in SETUP.read_text(encoding="utf-8")

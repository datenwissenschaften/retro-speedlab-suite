import pytest

from retrospeedlab.games.speedrun import comet_courier
from retrospeedlab.search.workflow.wrapper import game_wrapper


def test_a_game_wrapper_is_found_by_its_slug() -> None:
    assert game_wrapper("comet_courier") is comet_courier.Wrapper
    with pytest.raises(ModuleNotFoundError):
        game_wrapper("no_such_game")

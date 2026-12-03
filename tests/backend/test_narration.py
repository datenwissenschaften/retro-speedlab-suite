import asyncio
import json
from dataclasses import replace

import httpx
import pytest
import respx

from retrospeedlab.backend.commentary.chat_relay import ChatRelay
from retrospeedlab.backend.commentary.commentator import Commentator
from retrospeedlab.backend.commentary.feed import CommentaryFeed
from retrospeedlab.backend.commentary.prompt import COMMENTARY_LIMIT, commentary_prompt
from retrospeedlab.backend.live.speedrun import Speedrun
from retrospeedlab.backend.narration.events import (
    FASTER,
    LAB_FINISHED,
    LAB_STARTED,
    MOVED,
    SEGMENT,
    START,
    STUCK,
    UPDATE,
    WON,
    event_kind,
)
from retrospeedlab.backend.narration.facts import clock, facts, spoken
from retrospeedlab.backend.narration.line import validated_line
from retrospeedlab.backend.narration.moment import Moment, last_shown, read_moment
from retrospeedlab.backend.narration.openrouter import ANSWER_TOKENS, COMPLETIONS_URL, complete
from retrospeedlab.backend.narration.watcher import same_game
from retrospeedlab.backend.restream.titles import FACTS, template_title
from retrospeedlab.backend.streamelements.session import STREAM_ELEMENTS_API_BASE

from .moments import IDLE, WORKING, moment, speedrun_metadata
from .moments import STUCK as STUCK_AT_TOWER
from .switches import SWITCHED_OFF

FEED_SIZE = 20


def _answer(text: str) -> dict:
    return {"choices": [{"message": {"content": text}}]}


OPENROUTER = {"api_key": "key", "model": "anthropic/claude-haiku-5.5"}


def test_clock_cuts_to_hundredths_like_the_overlay() -> None:
    assert clock(74.75895) == "1:14.75"
    assert clock(59.996) == "0:59.99"
    assert clock(150.35) == "2:30.35"


def test_events_follow_the_run() -> None:
    base = moment(7, 74.76, None, IDLE)
    assert event_kind(None, base) == START
    assert event_kind(base, base) is None
    assert event_kind(base, moment(8, 80.0, None, IDLE)) == SEGMENT
    assert event_kind(base, moment(7, 70.0, None, IDLE)) == FASTER
    assert event_kind(base, moment(7, 74.76, STUCK_AT_TOWER, IDLE)) == STUCK
    assert event_kind(base, moment(7, 74.76, STUCK_AT_TOWER, WORKING)) == LAB_STARTED
    assert event_kind(moment(7, 74.76, None, WORKING), base) == LAB_FINISHED


def test_a_turn_change_starts_the_new_live_game_without_the_old_ones_movie() -> None:
    before = moment(7, 74.76, None, IDLE)
    after = replace(before, slug="other-game", won=True, movie=None)
    previous = same_game(before, after)

    assert previous is None and event_kind(previous, after) == START
    assert last_shown(previous, after).movie is None


def _route(best: dict, segments: int, seconds: float) -> Moment:
    metadata = speedrun_metadata(segments, seconds, None, IDLE)
    metadata["speedrun"]["movie"] = best["speedrun"]["movie"]
    return read_moment(Speedrun.model_validate(metadata["speedrun"]), metadata)


def test_a_slower_way_back_into_the_same_state_is_no_new_segment() -> None:
    best = speedrun_metadata(3, 87.52, None, IDLE)
    shown = _route(best, 3, 87.52)
    backtracked = _route(best, 2, 36.44)
    slower_again = _route(best, 3, 141.9)

    assert event_kind(shown, backtracked) is None
    assert event_kind(backtracked, slower_again) is None
    assert event_kind(slower_again, moment(4, 150.0, None, IDLE)) == SEGMENT
    assert event_kind(slower_again, moment(3, 80.0, None, IDLE)) == FASTER


def test_the_movie_coming_back_after_a_search_restart_is_no_new_segment() -> None:
    shown = moment(7, 74.76, None, IDLE)
    restarted = replace(shown, movie=None)

    assert event_kind(shown, restarted) is None
    remembered = last_shown(shown, restarted)
    assert event_kind(remembered, shown) is None
    assert event_kind(remembered, moment(8, 80.0, None, IDLE)) == SEGMENT


def test_facts_carry_the_lab_commit_after_the_lab_run() -> None:
    data = facts(moment(7, 74.76, None, WORKING), moment(7, 74.76, None, IDLE), LAB_FINISHED)
    assert "Claude's latest lab commit: Jump the Tower2 gap" in data
    assert "1:14.76" in data
    assert "TAS" not in data


def test_prompt_lists_recent_lines_oldest_first() -> None:
    prompt = commentary_prompt("- Game: Pixel Pilgrim", ["First line.", "Second line."])
    assert prompt.index("First line.") < prompt.index("Second line.")
    assert "(nothing yet)" in commentary_prompt("- data", [])


def test_validation_accepts_facts_and_rejects_inventions() -> None:
    data = facts(None, moment(7, 74.76, STUCK_AT_TOWER, IDLE), STUCK)
    assert validated_line('"Stuck at Tower2 after 3 searches, 1:14.76 in."', data, COMMENTARY_LIMIT).startswith("Stuck")
    with pytest.raises(ValueError, match="numbers"):
        validated_line("Stuck at Tower2 after 9 searches.", data, COMMENTARY_LIMIT)
    with pytest.raises(ValueError, match="characters"):
        validated_line("a" * (COMMENTARY_LIMIT + 1), data, COMMENTARY_LIMIT)
    with pytest.raises(ValueError, match="hashtag or a link"):
        validated_line("Stuck again #speedrun", data, COMMENTARY_LIMIT)
    with pytest.raises(ValueError, match="one line"):
        validated_line("Stuck.\nAgain.", data, COMMENTARY_LIMIT)


@respx.mock
def test_complete_sends_the_model_and_reads_the_answer() -> None:
    route = respx.post(COMPLETIONS_URL).mock(return_value=httpx.Response(200, json=_answer("Tower2 again.")))
    assert asyncio.run(complete(OPENROUTER, "system", "prompt")) == "Tower2 again."
    request = route.calls.last.request
    assert request.headers["Authorization"] == "Bearer key"
    assert b"anthropic/claude-haiku-5.5" in request.content


@respx.mock
def test_complete_does_not_retry_a_refusal() -> None:
    route = respx.post(COMPLETIONS_URL).mock(return_value=httpx.Response(401))
    with pytest.raises(httpx.HTTPStatusError):
        asyncio.run(complete(OPENROUTER, "system", "prompt"))
    assert route.call_count == 1


@respx.mock
def test_complete_leaves_the_answer_room_after_the_reasoning() -> None:
    route = respx.post(COMPLETIONS_URL).mock(return_value=httpx.Response(200, json=_answer("Tower2 again.")))
    asyncio.run(complete(OPENROUTER, "system", "prompt"))
    body = json.loads(route.calls.last.request.content)
    assert body["max_tokens"] - body["reasoning"]["max_tokens"] >= ANSWER_TOKENS


@respx.mock
def test_commentator_adds_and_relays_notable_lines() -> None:
    text = "New ground: Bridge2."
    route = respx.post(COMPLETIONS_URL).mock(return_value=httpx.Response(200, json=_answer(text)))
    respx.get(f"{STREAM_ELEMENTS_API_BASE}/channels/me").mock(return_value=httpx.Response(200, json={"_id": "se"}))
    chat = respx.post(f"{STREAM_ELEMENTS_API_BASE}/bot/se/say").mock(return_value=httpx.Response(200, json={}))
    feed = CommentaryFeed(FEED_SIZE)
    commentator = Commentator(OPENROUTER, feed, ChatRelay(), SWITCHED_OFF)
    asyncio.run(commentator.observe(None, moment(7, 74.76, None, IDLE), START))
    asyncio.run(commentator.observe(None, moment(7, 74.76, None, IDLE), None))
    asyncio.run(commentator.observe(None, moment(8, 80.0, None, IDLE), SEGMENT))
    asyncio.run(commentator.observe(None, moment(9, 90.0, None, IDLE), SEGMENT))
    assert [line.kind for line in feed.lines()] == [START, SEGMENT, SEGMENT]
    assert route.call_count == 3
    assert chat.call_count == 1
    assert chat.calls.last.request.content == f'{{"message":"{text}"}}'.encode()


def test_facts_name_the_goal_of_the_searched_state() -> None:
    written = facts(None, moment(7, 74.76, None, IDLE), START)

    assert "What the AI has to do there: Cross the bridge" in written


def test_a_run_at_power_on_is_read() -> None:
    metadata = speedrun_metadata(0, 0.0, None, IDLE)
    metadata["speedrun"]["timing"] = {"power_on_seconds": 0.0, "start_seconds": None, "start_frame": None}

    current = read_moment(Speedrun.model_validate(metadata["speedrun"]), metadata)

    assert "0:00.00" in template_title(current, None, 0, FACTS)


def test_the_part_before_the_first_level_is_not_a_cleared_level() -> None:
    metadata = speedrun_metadata(0, 0.0, None, IDLE)

    current = read_moment(Speedrun.model_validate(metadata["speedrun"]), metadata)

    assert (current.finished_levels, current.level) == (1, "Level 2")


def test_a_game_without_levels_yet_is_in_the_opening() -> None:
    metadata = speedrun_metadata(0, 0.0, STUCK_AT_TOWER, IDLE)
    metadata["speedrun"]["levels"] = []
    metadata["speedrun"]["splits"] = []

    assert read_moment(Speedrun.model_validate(metadata["speedrun"]), metadata).level == "the opening"


def test_state_names_are_spoken_as_words_in_titles_and_facts() -> None:
    assert [spoken(state) for state in ("Level1", "Level6Column", "Menu")] == ["Level 1", "Level 6 Column", "Menu"]


def _won(searching: str) -> Moment:
    metadata = speedrun_metadata(7, 150.35, None, IDLE)
    metadata["speedrun"]["won"] = True
    metadata["speedrun"]["searching"] = searching
    return read_moment(Speedrun.model_validate(metadata["speedrun"]), metadata)


def test_after_the_win_the_facts_name_the_level_being_shortened() -> None:
    written = facts(None, _won("Forest"), UPDATE)

    assert "Pixel Pilgrim beaten in 2:30.35" in written
    assert "Shortening now: Forest in Level 1" in written
    assert "Best time for Level 1: 1:02.00" in written
    assert "Searching now" not in written and "Cross the bridge" not in written


def test_shortening_the_opening_names_the_start_menu_not_its_state() -> None:
    menu = replace(_won("Menu"), movie=_won("Forest").movie.model_copy(update={"part": "Menu"}))
    written = facts(None, menu, UPDATE)

    assert "Shortening now: the start menu" in written and "Menu" not in written
    assert event_kind(_won("Forest"), menu) == MOVED


def test_the_search_moving_to_another_level_is_an_event() -> None:
    searching = moment(7, 74.76, None, IDLE)

    assert event_kind(searching, _won("Bridge2")) == WON
    assert event_kind(_won("Bridge2"), _won("Forest")) == MOVED
    assert event_kind(_won("Forest"), _won("Play")) is None


@respx.mock
def test_commentary_starts_over_when_the_search_moves_on() -> None:
    route = respx.post(COMPLETIONS_URL).mock(return_value=httpx.Response(200, json=_answer("Level 1 now.")))
    respx.get(f"{STREAM_ELEMENTS_API_BASE}/channels/me").mock(return_value=httpx.Response(200, json={"_id": "se"}))
    respx.post(f"{STREAM_ELEMENTS_API_BASE}/bot/se/say").mock(return_value=httpx.Response(200, json={}))
    feed = CommentaryFeed(FEED_SIZE)
    commentator = Commentator(OPENROUTER, feed, ChatRelay(), SWITCHED_OFF)
    asyncio.run(commentator.observe(None, moment(7, 74.76, None, IDLE), START))
    asyncio.run(commentator.observe(None, moment(8, 80.0, None, IDLE), SEGMENT))
    asyncio.run(commentator.observe(None, _won("Forest"), None))

    assert [line.kind for line in feed.lines()] == [UPDATE]
    assert (
        "Your recent lines, oldest first:\n- (nothing yet)"
        in json.loads(route.calls.last.request.content)["messages"][1]["content"]
    )


def test_the_title_after_the_win_names_the_record_and_the_level_being_shortened() -> None:
    titles = [template_title(_won("Forest"), None, rotation, FACTS) for rotation in range(2)]

    assert titles[0] == "Pixel Pilgrim beaten by an AI in 2:30.35 | now shortening Level 1"
    assert all("2:30.35" in title and "Level 1" in title for title in titles)

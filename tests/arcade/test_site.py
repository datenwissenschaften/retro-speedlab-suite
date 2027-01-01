import json
import shutil
import subprocess
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, cast

import msgspec
import pytest

from retrospeedlab.arcade import itch, site
from retrospeedlab.arcade.console import cartridge
from retrospeedlab.arcade.site import (
    FONT,
    cut,
    genre_chips,
    highscore,
    index,
    panel,
    rating,
    record_movie,
    site_games,
    versioned,
)
from retrospeedlab.engine.collection import CollectionGame
from retrospeedlab.engine.pad import packed
from retrospeedlab.engine.route import parse_route
from retrospeedlab.engine.verify import won_at
from retrospeedlab.experiments import EXPERIMENTS
from retrospeedlab.games.speedrun.routes import RUNS, load_route, route_frames

# a hook fits one line on a phone-width cartridge
HOOK_LENGTH = 36

ARCADE = Path(site.__file__).parent
ENGAGEMENT = ARCADE / "engagement.js"
UNSAVED_RUN = ARCADE / "unsaved_run.js"
RELEASE = ARCADE / "release.js"
ACCOUNT = ARCADE / "account.js"
GHOST = ARCADE / "ghost.js"
RATING = ARCADE / "rating.js"
RACE_HOUR = ARCADE / "race_hour.js"
CHALLENGE = ARCADE / "challenge.js"
TICKER = ARCADE / "ticker.js"
TABLE = ARCADE / "table.js"
RECORD_MOVIE = RUNS / "comet_courier" / "full.route"
STORAGE = """globalThis.localStorage = {
  items: new Map(),
  get length() { return this.items.size },
  key(index) { return [...this.items.keys()][index] ?? null },
  getItem(key) { return this.items.get(key) ?? null },
  setItem(key, value) { this.items.set(key, String(value)) },
  removeItem(key) { this.items.delete(key) },
};
globalThis.sessionStorage = {
  items: new Map(),
  getItem(key) { return this.items.get(key) ?? null },
  setItem(key, value) { this.items.set(key, String(value)) },
  removeItem(key) { this.items.delete(key) },
};
const fiveMinutesOfInputs = 'A'.repeat(24000);"""
FIVE_MINUTES_OF_INPUTS = "A" * 24000
GAMES = site_games()
SURFACE = "games_cards"
RELEASED = date(2026, 11, 14)
CURRENT = ["comet_courier", "drumfort", "hushbeat"]
UNAVAILABLE = {
    "network error": "async () => { throw new TypeError('network error') }",
    "timeout": "async () => { throw new DOMException('timed out', 'TimeoutError') }",
    "non-200": "async () => ({ ok: false, status: 503 })",
    "unknown mode": "async () => ({ ok: true, json: async () => ({ mode: 'random', items: [] }) })",
}
NO_NODE = "the site tests need node on the PATH"


class RankItems(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.surfaces: list[str] = []
        self.items: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if "data-rank-surface" in attributes:
            self.surfaces.append(str(attributes["data-rank-surface"]))
        if "data-rank-item" in attributes:
            self.items.append(str(attributes["data-rank-item"]))


def node(script: str) -> object:
    executable = shutil.which("node")
    if executable is None:
        pytest.skip(NO_NODE)
    prelude = (
        f"import {{ merged, ranking }} from '{ENGAGEMENT.as_uri()}';"
        f"import {{ dropUnsaved, keepUnsaved, unsavedRun }} from '{UNSAVED_RUN.as_uri()}';"
        f"import {{ isNew }} from '{RELEASE.as_uri()}';"
        f"import {{ accountLink, signedInPlayer }} from '{ACCOUNT.as_uri()}';"
        f"import {{ hasBest, routeInputs }} from '{GHOST.as_uri()}';"
        f"import {{ PLAY_PROMPT, RETRY_LINE, SAVE_LEVEL, SHARE_TEXT, abTest, challengeLine, playPrompt, retryLine, "
        f"saveLevel, saveLevelLabel, savedLevel, sharedRun, shareText }} "
        f"from '{CHALLENGE.as_uri()}';"
        f"import {{ NO_RUN, complete, firstAsk, followed, keepsKeys, leaving, sent }} from '{RATING.as_uri()}';"
        f"import {{ showRace, startsLine }} from '{RACE_HOUR.as_uri()}';"
        f"import {{ WEEKLY_LINE, myTime, tickerItems, weeklyLine }} from '{TICKER.as_uri()}';"
        f"import {{ tableRows }} from '{TABLE.as_uri()}';"
        f"console.info = () => {{}}; {STORAGE}"
    )
    command = [executable, "--input-type=module", "-e", f"{prelude} console.log(JSON.stringify(await {script}))"]
    return json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)


def merged(current: list[str], served: list[str]) -> object:
    return node(f"merged({json.dumps(current)}, {json.dumps(served)})")


def ranking(fetch: str) -> object:
    return node(f"(globalThis.fetch = {fetch}, ranking('{SURFACE}'))")


def test_without_node_the_site_tests_skip(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(pytest.skip.Exception, match=NO_NODE):
        node("true")


def test_the_index_carries_every_game_as_a_rank_item_in_the_current_order() -> None:
    parser = RankItems()
    parser.feed(index(GAMES))
    assert parser.surfaces == [SURFACE]
    assert parser.items == [game.slug for game in GAMES]


def test_genre_chips_list_only_the_genre_words_two_games_share() -> None:
    genres = ["Momentum platformer", "Vertical shooter", "Gravity-flip platformer"]
    games = [
        CollectionGame(number, f"game_{number}", "Game", "1.0.0", RELEASED, genre, "Pitch", "Hero", "Story", "Hook", {})
        for number, genre in enumerate(genres)
    ]
    chips = genre_chips(games)
    assert 'data-genre="platformer"' in chips
    assert ">Platformer</button>" in chips
    assert "shooter" not in chips


def test_a_game_released_on_no_iso_date_is_refused() -> None:
    dotted: dict[str, Any] = {**msgspec.structs.asdict(GAMES[0]), "released": "14.11.2026"}
    with pytest.raises(msgspec.ValidationError, match="released"):
        msgspec.convert(dotted, CollectionGame)


def test_a_game_is_new_for_fourteen_days_after_its_release() -> None:
    assert node("isNew('2026-11-14', Date.parse('2026-11-27T23:59Z'))") is True
    assert node("isNew('2026-11-14', Date.parse('2026-11-28T00:00Z'))") is False


def test_a_fixed_answer_keeps_the_current_order() -> None:
    answer: dict[str, object] = {"surface": SURFACE, "mode": "fixed", "reason": "switched off", "items": []}
    fetch = f"async () => ({{ ok: true, json: async () => ({json.dumps(answer)}) }})"
    assert ranking(fetch) == answer
    assert merged(CURRENT, []) == CURRENT


@pytest.mark.parametrize("failure", UNAVAILABLE)
def test_an_unavailable_ranking_is_fixed(failure: str) -> None:
    fixed: dict[str, object] = {"surface": SURFACE, "mode": "fixed", "reason": "ranking unavailable", "items": []}
    assert ranking(UNAVAILABLE[failure]) == fixed


def test_the_served_order_comes_first_and_missing_cards_follow_in_the_current_order() -> None:
    assert merged(CURRENT, ["hushbeat", "comet_courier"]) == ["hushbeat", "comet_courier", "drumfort"]


def test_unknown_and_repeated_served_items_are_ignored() -> None:
    assert merged(CURRENT, ["zenith_rush", "drumfort", "drumfort"]) == ["drumfort", "comet_courier", "hushbeat"]


def run(version: str, frames: int) -> str:
    return f"{{ version: '{version}', frames: {frames}, inputs: fiveMinutesOfInputs, won: true }}"


def test_an_unsaved_win_survives_for_its_game_and_version_and_only_its_replay_data_is_kept() -> None:
    kept = node(f"(keepUnsaved('caromfist', {run('1.0.0', 18000)}), unsavedRun('caromfist', '1.0.0'))")
    assert kept == {"version": "1.0.0", "frames": 18000, "inputs": FIVE_MINUTES_OF_INPUTS}
    assert node(f"(keepUnsaved('caromfist', {run('1.0.0', 18000)}), unsavedRun('floeporter', '1.0.0'))") is None


def test_a_newer_win_replaces_the_unsaved_one_and_a_new_version_drops_it() -> None:
    newer = f"keepUnsaved('caromfist', {run('1.0.0', 18000)}), keepUnsaved('caromfist', {run('1.0.0', 17000)})"
    assert node(f"({newer}, unsavedRun('caromfist', '1.0.0').frames)") == 17000
    dropped = f"keepUnsaved('caromfist', {run('1.0.0', 18000)}), unsavedRun('caromfist', '1.1.0')"
    assert node(f"({dropped}, [unsavedRun('caromfist', '1.0.0'), localStorage.length])") == [None, 0]


def test_a_saved_or_dismissed_win_is_dropped_and_blocked_storage_keeps_nothing() -> None:
    assert (
        node(f"(keepUnsaved('caromfist', {run('1.0.0', 18000)}), dropUnsaved('caromfist'), localStorage.length)") == 0
    )
    blocked = "localStorage.getItem = () => { throw new DOMException('blocked', 'SecurityError') }"
    assert node(f"({blocked}, unsavedRun('caromfist', '1.0.0'))") is None


def test_a_signed_out_visitor_gets_a_discord_sign_in_that_returns_to_the_page() -> None:
    link = node("accountLink(null, 'https://games.retrospeedlab.com/caromfist/')")
    assert link == {
        "text": "Sign in with Discord",
        "href": "https://api.retrospeedlab.com/auth/discord/login?rd=https%3A%2F%2Fgames.retrospeedlab.com%2Fcaromfist%2F",
    }
    signed_in = node("accountLink({ name: 'Ada' }, 'https://games.retrospeedlab.com/')")
    assert signed_in == {
        "text": "Ada · Your runs",
        "href": "https://www.retrospeedlab.com/me?utm_source=games&utm_medium=site&utm_campaign=games&utm_content=account",
    }


def test_an_unreachable_or_signed_out_session_reads_as_no_player() -> None:
    assert node(f"(globalThis.fetch = {UNAVAILABLE['network error']}, signedInPlayer())") is None
    assert node(f"(globalThis.fetch = {UNAVAILABLE['non-200']}, signedInPlayer())") is None
    signed_out = "async () => ({ ok: true, json: async () => null })"
    assert node(f"(globalThis.fetch = {signed_out}, signedInPlayer())") is None


def race_line(game: str, live: bool, fetch: str) -> object:
    answer = json.dumps({"live": live, "board": {"game": game}})
    served = fetch.replace("ANSWER", answer)
    line = "{ dataset: { race: 'comet_courier' }, textContent: 'stale', hidden: false }"
    return node(f"(async (line) => {{ globalThis.fetch = {served}; await showRace(line); return line }})({line})")


def test_the_race_games_page_says_the_race_hour_is_live_only_during_the_hour() -> None:
    served = "async () => ({ ok: true, json: async () => (ANSWER) })"
    live = {"dataset": {"race": "comet_courier"}, "textContent": "Race hour live now, race the AI", "hidden": False}
    assert race_line("comet_courier", True, served) == live
    for game, racing in (("comet_courier", False), ("blinkwisp", True)):
        assert race_line(game, racing, served) == {**live, "textContent": "", "hidden": True}
    assert race_line("comet_courier", True, UNAVAILABLE["network error"]) == {**live, "textContent": "stale"}


def test_the_ghost_reads_the_record_movie_into_the_inputs_the_engine_replays() -> None:
    expected = [packed(buttons) for buttons in route_frames(load_route(RECORD_MOVIE))]
    assert node(f"Array.from(routeInputs({json.dumps(RECORD_MOVIE.read_text(encoding='utf-8'))}))") == expected


def test_the_ghost_unlocks_with_a_verified_run_of_the_signed_in_player() -> None:
    bests = "{ bests: [{ game: 'keytooth' }] }"
    assert node(f"[hasBest(null, 'keytooth'), hasBest({bests}, 'caromfist'), hasBest({bests}, 'keytooth')]") == [
        False,
        False,
        True,
    ]


def test_a_saved_run_shares_as_one_line_with_the_daily_number_the_game_the_time_and_the_ai() -> None:
    assert node("shareText('result', 12, 'Storm Spire', 102.37, 100.07)") == (
        "RetroSpeedLab Daily #12 · Storm Spire · 1:42.37 · 2.30 s behind the AI 🤖"
    )
    assert node("shareText('result', null, 'Storm Spire', 99.5, 100)") == (
        "RetroSpeedLab · Storm Spire · 1:39.50 · 0.50 s faster than the AI 🤖"
    )
    assert node("shareText('dare', 12, 'Storm Spire', 102.37, null)") == (
        "I ran Storm Spire in 1:42.37 on RetroSpeedLab Daily #12. Can you beat me? 🤖"
    )


def test_a_challenge_link_names_only_a_run_key_and_dares_with_its_time() -> None:
    run = "12-0123456789abcdef"
    searches = [f"?vs={run}&utm_source=share", f"?vs=../{run}", f"?vs=1234567890{run[2:]}", ""]
    assert node(f"{json.dumps(searches)}.map(sharedRun)") == [run, None, None, None]
    assert node("[challengeLine('beat_it', 'Ada', 102.37), challengeLine('race_ghost', 'Ada', 102.37)]") == [
        "Ada ran 1:42.37. Think you can beat it?",
        "Race Ada's ghost: 1:42.37 to beat. I'll be watching.",
    ]


def test_a_first_timer_is_prompted_to_play_by_the_play_prompt_tests_variant() -> None:
    variants = node("PLAY_PROMPT.choices")
    assert variants == list(EXPERIMENTS["play_prompt"].variants)
    assert node(f"{json.dumps(variants)}.map((wording) => playPrompt(wording, 293.67))") == [
        "Beat the AI's 4:53.67",
        "My record: 4:53.67. Think you're faster?",
    ]


def test_a_campaign_run_that_ends_without_a_win_asks_to_continue_in_the_retry_line_tests_variant() -> None:
    variants = node("RETRY_LINE.choices")
    assert variants == list(EXPERIMENTS["retry_line"].variants)
    assert node(f"{json.dumps(variants)}.map((wording) => retryLine(wording, 1, [31.5, 64.25]))") == [
        "Game over on level 2. Continue?",
        "Level 2 stopped you. I clear it at 1:04.25. Continue?",
    ]
    assert node("retryLine('my_split', 0, [])") == "Game over on level 1. Continue?"


def test_a_player_is_offered_to_save_a_lost_run_in_the_save_level_tests_variant() -> None:
    variants = node("SAVE_LEVEL.choices")
    assert variants == list(EXPERIMENTS["save_level"].variants)
    assert node(f"{json.dumps(variants)}.map((wording) => saveLevelLabel(wording, 1))") == [
        "Save level 2",
        "Put level 2 on the board",
    ]


def save_level(fetch: str) -> list[object]:
    run = "{ version: '1.2.0', frames: 3, inputs: 'AAAA', level: 1, playing: false }"
    script = f"saveLevel('comet_courier', {run}).then((shown) => [shown, globalThis.sent])"
    return cast(list[object], node(f"(globalThis.fetch = {fetch}, {script})"))


def test_a_lost_run_is_sent_signed_in_with_only_its_replay_data_and_names_the_level_the_board_keeps() -> None:
    answer = "json: async () => ({ outcome: 'saved', level: 1, sign_in: null })"
    sending = "JSON.parse(options.body)"
    capture = f"async (url, options) => ((globalThis.sent = [url, options.method, options.credentials, {sending}]), "
    capture += f"{{ ok: true, {answer} }})"
    assert save_level(capture) == [
        {"saved": True, "signIn": None, "text": "Unlocked: level 2 is on the board"},
        [
            "https://api.retrospeedlab.com/highscores/comet_courier/levels",
            "POST",
            "include",
            {"version": "1.2.0", "frames": 3, "inputs": "AAAA"},
        ],
    ]
    kept = "async () => ({ ok: true, json: async () => ({ outcome: 'kept', level: 3, sign_in: null }) })"
    assert save_level(kept)[0] == {"saved": False, "signIn": None, "text": "Your level 4 stays on the board"}


def test_a_signed_out_players_lost_run_goes_to_the_discord_sign_in_and_comes_back_on_the_board() -> None:
    address = "https://discord.com/oauth2/authorize?state=s"
    answer = f"{{ outcome: 'claimed', level: 1, sign_in: '{address}' }}"
    claimed = f"async () => ({{ ok: true, json: async () => ({answer}) }})"
    assert save_level(claimed)[0] == {"saved": False, "signIn": address, "text": "Verified. On to Discord…"}
    assert node("[savedLevel('saved', 2), savedLevel('kept', 4)]") == [
        "Unlocked: level 3 is on the board",
        "Your level 5 stays on the board",
    ]


def test_a_refused_or_unreachable_level_save_says_why_and_counts_as_no_save() -> None:
    detail = "The replay wins on frame 9; save it as a won run"
    refused = f"async () => ({{ ok: false, json: async () => ({{ detail: '{detail}' }}) }})"
    assert save_level(refused)[0] == {"saved": False, "signIn": None, "text": detail}
    offline = "async () => { throw new TypeError('network error') }"
    unreachable = "The server could not be reached; try again"
    assert save_level(offline)[0] == {"saved": False, "signIn": None, "text": unreachable}


def test_a_shipped_play_prompt_shows_its_winner_but_no_longer_watches_for_views() -> None:
    served = {"variants": {}, "shipped": {"play_prompt": "dare"}}
    fetch = f"async () => ({{ ok: true, json: async () => ({json.dumps(served)}) }})"
    watcher = "class { constructor() { throw new Error('a view was watched') } }"
    script = "abTest(PLAY_PROMPT).then((test) => (test.view({}), test.variant))"
    assert node(f"(globalThis.fetch = {fetch}, globalThis.IntersectionObserver = {watcher}, {script})") == "dare"


@pytest.mark.parametrize(
    ("served", "url"),
    [
        ({"variants": {"share_text": "dare"}, "shipped": {}}, "https://x.test/share?share_text=dare"),
        ({"variants": {}, "shipped": {"share_text": "dare"}}, "https://x.test/share"),
    ],
)
def test_a_shared_link_names_the_share_text_only_while_it_is_tested(served: dict[str, object], url: str) -> None:
    fetch = f"async () => ({{ ok: true, json: async () => ({json.dumps(served)}) }})"
    script = "abTest(SHARE_TEXT).then((test) => test.tag('https://x.test/share'))"
    assert node(f"(globalThis.fetch = {fetch}, {script})") == url


def records(script: str) -> list[dict[str, str]]:
    found = node(script)
    assert isinstance(found, list)
    return cast(list[dict[str, str]], found)


def test_the_ticker_names_my_time_for_the_daily_and_weekly_and_the_race_hour_slot() -> None:
    board = "{ title: 'Drumfort', entries: [{ ai: false, seconds: 99.5 }, { ai: true, seconds: 100 }] }"
    race = "{ live: false, starts: '2026-12-24T18:00:00Z', ends: '2026-12-24T19:00:00Z', board: { entries: [] } }"
    utc = "new Intl.DateTimeFormat('en', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: 'UTC' })"
    items = records(f"tickerItems({{ number: 12, board: {board} }}, null, {race}, {utc})")
    assert [(item["key"], item["label"]) for item in items] == [("daily", "Daily #12"), ("race", "Race hour")]
    assert items[0]["line"] == "My time: 1:40.00"
    assert "18:00" in items[1]["line"] and "19:00" in items[1]["line"]
    assert node(f"[myTime({{ entries: [] }}), startsLine({{ ...{race}, live: true }}, {utc})]") == [
        "No time from me yet",
        "Race hour live now, race the AI",
    ]


def test_the_tickers_weekly_challenge_reads_the_weekly_line_tests_variant() -> None:
    variants = node("WEEKLY_LINE.choices")
    assert variants == list(EXPERIMENTS["weekly_line"].variants)
    board = "{ title: 'Drumfort', entries: [{ ai: true, seconds: 100 }] }"
    assert node(f"{json.dumps(variants)}.map((wording) => weeklyLine(wording, {board}))") == [
        "My time: 1:40.00",
        "Beat my 1:40.00 by Sunday",
    ]
    assert node(f"{json.dumps(variants)}.map((wording) => weeklyLine(wording, {{ entries: [] }}))") == [
        "No time from me yet",
        "Fastest by Sunday gets a shout-out",
    ]
    items = records(f"tickerItems(null, {{ board: {board} }}, null, null, 'deadline')")
    assert [(item["key"], item["line"]) for item in items] == [("weekly", "Beat my 1:40.00 by Sunday")]


def test_the_board_puts_my_record_among_real_players_and_fills_five_rows_with_open_slots() -> None:
    ai = "{ ai: true, place: 2, name: 'RetroSpeedLab', seconds: 100 }"
    human = "{ ai: false, place: 1, name: 'Ada', seconds: 99 }"
    rows = records(f"tableRows({{ entries: [{human}, {ai}] }})")
    assert rows == [
        {"kind": "player", "place": "#1", "name": "Ada", "time": "1:39.00"},
        {"kind": "record", "place": "#2", "name": "Record to beat", "time": "1:40.00"},
        *[{"kind": "open", "place": "--", "name": "Your name here", "time": "-:--.--"}] * 3,
    ]
    humans = ", ".join(f"{{ ai: false, place: {place}, name: 'P{place}', seconds: {place} }}" for place in range(1, 8))
    assert [row["kind"] for row in records(f"tableRows({{ entries: [{humans}] }})")] == ["player"] * 5


def test_the_board_lists_the_furthest_levels_below_every_win_before_its_open_slots() -> None:
    ai = "{ ai: true, place: 1, name: 'RetroSpeedLab', seconds: 100 }"
    levels = "[{ place: 2, name: 'Cy', level: 3 }, { place: 3, name: 'Ada', level: 0 }]"
    rows = records(f"tableRows({{ entries: [{ai}], levels: {levels} }})")
    assert rows == [
        {"kind": "record", "place": "#1", "name": "Record to beat", "time": "1:40.00"},
        {"kind": "level", "place": "#2", "name": "Cy", "time": "Level 4"},
        {"kind": "level", "place": "#3", "name": "Ada", "time": "Level 1"},
        *[{"kind": "open", "place": "--", "name": "Your name here", "time": "-:--.--"}] * 2,
    ]


def test_every_card_says_its_hook_in_one_short_line_and_not_the_long_pitch() -> None:
    page = index(GAMES)[index(GAMES).index("<main>") :]
    assert set(site.HOOKS) == {game.slug for game in GAMES}
    assert all(len(hook) <= HOOK_LENGTH for hook in site.HOOKS.values())
    assert all(site.HOOKS[game.slug] in page and game.pitch not in page for game in GAMES)


def test_the_sprite_and_icons_ship_with_the_site_and_the_pages_use_them() -> None:
    pages = index(GAMES) + highscore(GAMES[0])
    for image in site.IMAGES:
        assert (ARCADE / image).read_bytes()[8:12] == b"WEBP"
        assert image in pages


def test_the_published_movie_ends_on_the_frame_its_route_wins() -> None:
    assert cut((("START", 1), ("RIGHT", 90), ("A", 5)), 50) == (("START", 1), ("RIGHT", 49))
    inputs = bytes(packed(buttons) for buttons in route_frames(parse_route(record_movie("comet_courier"))))
    assert won_at(cartridge("comet_courier"), inputs) == len(inputs)


def progress(playing: bool, endless: bool, won: bool) -> dict[str, object]:
    return {"version": "1.0.0", "playing": playing, "endless": endless, "won": won, "level": 0, "frames": 1}


def asked(*progresses: dict[str, object]) -> object:
    step = "(shown) => { const next = followed(run, shown); run = next.run; return next.ask }"
    return node(f"((run) => {json.dumps(progresses)}.map({step}))(NO_RUN)")


TITLE, CAMPAIGN, ENDLESS = progress(False, False, False), progress(True, False, False), progress(True, True, False)
WON = progress(True, False, True)


def test_a_won_campaign_run_asks_for_a_rating_when_the_win_shows() -> None:
    assert asked(TITLE, CAMPAIGN, WON, TITLE) == [False, False, True, False]


def test_a_campaign_run_that_ends_without_a_win_or_is_restarted_asks_for_a_rating() -> None:
    assert asked(TITLE, CAMPAIGN, TITLE, CAMPAIGN, {**TITLE, "frames": 0}) == [False, False, True, False, True]


def test_an_endless_run_asks_for_nothing() -> None:
    assert asked(TITLE, ENDLESS, TITLE) == [False, False, False]


def test_the_mouse_leaving_through_the_top_of_the_window_asks_for_a_rating() -> None:
    events = [{"relatedTarget": None, "clientY": 0}, {"relatedTarget": None, "clientY": 200}]
    inside = "{ relatedTarget: {}, clientY: 0 }"
    assert node(f"[...{json.dumps(events)}, {inside}].map(leaving)") == [True, False, False]


def test_the_card_shows_once_per_game_and_visit_and_not_at_all_with_blocked_storage() -> None:
    assert node("[firstAsk('hushbeat'), firstAsk('hushbeat'), firstAsk('windrung')]") == [True, False, True]
    blocked = "sessionStorage.getItem = () => { throw new DOMException('blocked', 'SecurityError') }"
    assert node(f"({blocked}, firstAsk('hushbeat'))") is False


def test_send_waits_for_stars_in_every_category() -> None:
    full = "{ gameplay: 5, graphics: 4, sound: 3, controls: 2, fun: 1 }"
    assert node(f"complete({full})") is True
    assert node("complete({ gameplay: 5, graphics: 4, sound: 3, controls: 2 })") is False
    assert node(f"complete({{ ...{full}, fun: 0 }})") is False
    assert node(f"complete({{ ...{full}, fun: 4.5 }})") is False


def test_a_click_on_the_card_leaves_the_keyboard_with_the_game() -> None:
    button = "{ addEventListener(name, listener) { this.listener = listener } }"
    event = "{ prevented: false, preventDefault() { this.prevented = true } }"
    script = f"((button, event) => (keepsKeys(button), button.listener(event), event.prevented))({button}, {event})"
    assert node(script) is True


def test_a_rating_sends_the_version_the_visit_every_score_and_no_take_yet() -> None:
    scores = {"gameplay": 5, "graphics": 4, "sound": 3, "controls": 2, "fun": 1}
    body = "{ ...JSON.parse(options.body), visit: typeof JSON.parse(options.body).visit }"
    capture = f"async (url, options) => (globalThis.posted = [url, options.credentials, {body}], {{ ok: true }})"
    posted = node(f"(globalThis.fetch = {capture}, sent('hushbeat', '1.0.0', {json.dumps(scores)}).then(() => posted))")
    assert posted == [
        "https://api.retrospeedlab.com/games/hushbeat/ratings",
        "include",
        {"version": "1.0.0", "visit": "string", **scores, "take": None},
    ]
    assert node(f"(globalThis.fetch = {UNAVAILABLE['non-200']}, sent('hushbeat', '1.0.0', {{}}))") is False
    assert node(f"(globalThis.fetch = {UNAVAILABLE['network error']}, sent('hushbeat', '1.0.0', {{}}))") is False


def test_the_card_sits_in_the_controls_column_beside_the_game_and_hides_the_controls_while_open() -> None:
    column = "left:20px;width:calc(50vw - 53.4vh - 40px)"
    card = rating(GAMES[0])
    assert column in card and column in panel(GAMES[0], "../")
    assert f'data-game="{GAMES[0].slug}"' in card and " hidden>" in card
    assert ".lab24-rating:not([hidden])~.lab24-controls{display:none!important}" in card


def test_every_script_url_names_the_scripts_version_so_browsers_never_mix_old_and_new_files() -> None:
    assert versioned('<script src="../rating.js"></script>', "abc") == '<script src="../rating.js?v=abc"></script>'
    assert versioned('<script src="tracking.js"></script>', "abc") == '<script src="tracking.js?v=abc"></script>'
    assert versioned("from './engagement.js'", "abc") == "from './engagement.js?v=abc'"
    assert versioned("'./engagement.json'", "abc") == "'./engagement.json'"


def test_every_page_of_the_games_site_uses_the_self_hosted_font_and_never_google_fonts() -> None:
    game = GAMES[0]
    pages = [index(GAMES), highscore(game), panel(game, "../"), rating(game), itch.index(GAMES)]
    assert not [page for page in pages if "fonts.googleapis.com" in page or "fonts.gstatic.com" in page]
    assert f"url({FONT})" in index(GAMES) and f"url(../{FONT})" in highscore(game)
    assert (ARCADE / FONT).read_bytes()[:4] == b"wOF2"

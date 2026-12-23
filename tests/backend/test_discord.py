import asyncio
import json
from dataclasses import replace

import httpx
import respx

from retrospeedlab.backend.discord.lab import finished, followed_up, progress_text
from retrospeedlab.backend.discord.post import DISCORD_API, Announcement, announce, delete_message
from retrospeedlab.backend.discord.records import RecordHerald
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.lab_runs.model import LabRun, LabRunProgress
from retrospeedlab.backend.narration.moment import Moment
from retrospeedlab.backend.narration.watcher import same_game
from retrospeedlab.backend.twitch.clips import clipped_parts
from tests.backend.moments import IDLE, moment

SETTINGS = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
LEVEL = {"at": "2026-11-04T20:00:00+00:00", "kind": "level", "text": "Level 1 beaten in 1:02.3"}
BEST = {"at": "2026-11-04T21:00:00+00:00", "kind": "best", "text": "Level 1 in 1:01.0, 1.3 s faster"}


def herald_posts(*moments: tuple[Moment | None, Moment]) -> respx.Route:
    posted = respx.post(f"{DISCORD_API}/channels/records/messages").mock(return_value=httpx.Response(200))
    herald = RecordHerald(SETTINGS, "https://site/progress")
    for previous, current in moments:
        asyncio.run(herald.observe(previous, current, None))
    return posted


@respx.mock
def test_only_milestones_after_the_first_look_are_posted_with_a_role_ping() -> None:
    first = replace(moment(2, 30.0, None, IDLE), milestones=[LEVEL])
    later = replace(first, milestones=[LEVEL, BEST])

    posted = herald_posts((None, first), (first, later), (later, later))

    assert posted.call_count == 1
    body = json.loads(posted.calls[0].request.content)
    assert body["content"] == "<@&111>" and body["allowed_mentions"] == {"roles": ["111"]}
    assert body["embeds"][0]["title"] == "⚡ New best: Level 1 in 1:01.0, 1.3 s faster"


@respx.mock
def test_a_step_closer_to_the_goal_is_posted_without_a_ping() -> None:
    closer = {"at": "2026-11-06T10:00:00+00:00", "kind": "closer", "text": "Level 4 Upper: 145 frames before the goal"}
    first = replace(moment(2, 30.0, None, IDLE), milestones=[LEVEL])

    posted = herald_posts((None, first), (first, replace(first, milestones=[LEVEL, closer])))

    body = json.loads(posted.calls[0].request.content)
    assert body["embeds"][0]["title"] == "📍 Closer to the goal: Level 4 Upper: 145 frames before the goal"
    assert "<@&111>" not in body.get("content", "")


@respx.mock
def test_a_turn_change_to_another_live_game_posts_none_of_its_earlier_milestones() -> None:
    before = replace(moment(2, 30.0, None, IDLE), milestones=[LEVEL])
    after = replace(before, slug="other-game", milestones=[BEST])
    later = replace(after, milestones=[BEST, LEVEL])

    posted = herald_posts((None, before), (same_game(before, after), after), (same_game(after, later), later))

    assert [json.loads(call.request.content)["embeds"][0]["title"] for call in posted.calls] == [
        "🏆 Level beaten: Level 1 beaten in 1:02.3"
    ]


def test_the_follow_up_says_whether_the_search_moved_on() -> None:
    run = LabRun(stamp="2026-11-04T1000")
    moved = LabRunProgress(progressed=True, hours=1.5, seconds=28.5)

    post = followed_up(SETTINGS, run, moved, None, "https://site/lab")

    assert post.announcement.title == "📈 Did the change of 2026-11-04T1000 work?"
    assert "The search moved on 1.5 h later" in post.facts
    assert progress_text(moved) == "The search moved on 1.5 h later and reached 28.50 s further."
    assert progress_text(LabRunProgress(progressed=False, hours=None, seconds=0.0)).startswith("The search was still")


def test_a_clip_waits_for_the_level_whose_split_is_new_or_faster() -> None:
    now = moment(3, 40.0, None, IDLE)
    unbeaten = replace(now, level_seconds={})
    slower = replace(now, level_seconds={"Level 1": 63.5})
    one_frame_slower = replace(now, level_seconds={"Level 1": 62.03})

    assert clipped_parts(unbeaten, now, "level") == {"Level 1": "🏆 Level 1 beaten"}
    assert clipped_parts(slower, now, None) == {"Level 1": "⚡ Level 1 1.50 s faster"}
    assert clipped_parts(one_frame_slower, now, None) == {}
    assert clipped_parts(now, now, "faster") == {}
    assert clipped_parts(None, now, "won") == {"Full run": f"🎉 {now.game} beaten"}


def test_every_finished_lab_run_is_posted_and_only_a_shipped_one_pings() -> None:
    notes = finished(
        SETTINGS, LabRun(stamp="2026-11-05T0240", outcome="notes", minutes=17.2, subagents=5, commits=10), None, "l"
    ).announcement
    shipped = finished(
        SETTINGS, LabRun(stamp="2026-11-05T0600", outcome="deployed", minutes=9.0, subagents=4, commits=6), None, "l"
    ).announcement

    assert notes.title == "📝 The lab studied the game" and notes.role is None
    assert shipped.role == "222" and "17 min" in notes.text


@respx.mock
def test_a_rate_limited_post_waits_as_long_as_discord_asks(monkeypatch) -> None:
    limited = httpx.Response(429, headers={"Retry-After": "7.5"}, json={"retry_after": 7.5, "global": False})
    posted = respx.post(f"{DISCORD_API}/channels/maintainer/messages").mock(side_effect=[limited, httpx.Response(200)])
    waits: list[float] = []

    async def sleep(seconds: float) -> None:
        waits.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", sleep)
    asyncio.run(announce("token", Announcement("maintainer", None, "PR merged", "text", "https://github.com")))

    assert posted.call_count == 2
    assert waits == [7.5]


@respx.mock
def test_a_delete_keeps_a_pinned_message_and_takes_a_gone_one_for_done() -> None:
    url = f"{DISCORD_API}/channels/owner/messages"
    respx.get(f"{url}/1").mock(return_value=httpx.Response(200, json={"id": "1", "pinned": True}))
    respx.get(f"{url}/2").mock(return_value=httpx.Response(404))
    respx.get(f"{url}/3").mock(return_value=httpx.Response(200, json={"id": "3", "pinned": False}))
    deleted = respx.delete(f"{url}/3").mock(return_value=httpx.Response(204))

    for message in ("1", "2", "3"):
        asyncio.run(delete_message("bot-token", "owner", message))

    assert deleted.call_count == 1 and len(respx.calls) == 4

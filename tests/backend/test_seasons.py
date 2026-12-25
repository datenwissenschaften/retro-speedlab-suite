import asyncio
import json
from collections.abc import Iterator
from datetime import UTC, date, datetime

import pytest
import respx
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.discord.post import DISCORD_API
from retrospeedlab.backend.discord.settings import DiscordSettings
from retrospeedlab.backend.highscores.discord_login import TOKEN_URL, USER_URL
from retrospeedlab.backend.highscores.model import Highscore, VerifiedRun
from retrospeedlab.backend.highscores.store import kept_best
from retrospeedlab.backend.players.model import Player, PlayerChoices
from retrospeedlab.backend.players.store import chosen, forgotten
from retrospeedlab.backend.seasons import herald
from retrospeedlab.backend.seasons.archive import archive_finished_season
from retrospeedlab.backend.seasons.boards import period_boards
from retrospeedlab.backend.seasons.challenge import challenge_game
from retrospeedlab.backend.seasons.model import AnnouncedChallenge, ArchivedBoard, CrownedSeason, SeasonRun, SeasonTheme
from retrospeedlab.backend.seasons.periods import month_of, named_season, week_of
from retrospeedlab.backend.tech_stack.model import CollectionGame

from .test_highscores import ai_won, client, published
from .test_players import SAME_SITE, WWW, browser, signed_in

SETTINGS = DiscordSettings("token", "records", "lab", "clips", "news", "ideas", "111", "222")
NEWS_URL = f"{DISCORD_API}/channels/news/messages"
OCTOBER = datetime(2026, 10, 30, tzinfo=UTC)
NOVEMBER = datetime(2026, 11, 25, tzinfo=UTC)
ARCHIVED_AT = datetime(2030, 2, 1, 0, 5, tzinfo=UTC)
JANUARY_2030 = datetime(2030, 1, 15, tzinfo=UTC)
MONDAY_AFTER_FIRST_WEEK = datetime(2026, 11, 30, 0, 5, tzinfo=UTC)

__all__ = ["published"]


def game(number: int, slug: str) -> CollectionGame:
    return CollectionGame(
        number=number,
        slug=slug,
        title=slug.replace("_", " ").title(),
        version="1.0.0",
        released=date(2026, 11, 14),
        genre="Platformer",
        pitch="A game.",
    )


GAMES = [game(2, "blinkwisp"), game(1, "comet_courier"), game(3, "zenith_rush")]


@pytest.fixture(autouse=True)
def no_seasons() -> Iterator[None]:
    with Session(engine) as session:
        for table in (SeasonRun, ArchivedBoard, AnnouncedChallenge, CrownedSeason, SeasonTheme):
            session.execute(delete(table))
        session.commit()
    yield


def ran(slug: str, discord_id: str, name: str, frames: int, at: datetime) -> None:
    with Session(engine) as session:
        session.add(SeasonRun(game=slug, version="1.0.0", discord_id=discord_id, name=name, frames=frames, set_at=at))
        session.commit()


def kept(discord_id: str, name: str, frames: int, at: datetime) -> None:
    with Session(engine) as session:
        session.add(
            Highscore(
                game="comet_courier",
                version="1.0.0",
                discord_id=discord_id,
                name=name,
                frames=frames,
                inputs=b"",
                set_at=at,
            )
        )
        session.commit()


def courier_entries(boards: list) -> list[tuple[int, str, int]]:
    board = next(board for board in boards if board.game == "comet_courier")
    return [(entry.place, entry.name, entry.frames) for entry in board.entries]


def test_a_season_board_ranks_each_players_fastest_verified_run_of_the_month_against_the_ai() -> None:
    ai_won(3600)
    kept("7", "Speedy", 2900, OCTOBER)
    ran("comet_courier", "7", "Speedy", 3700, NOVEMBER)
    ran("comet_courier", "7", "Speedy", 3500, NOVEMBER)
    kept("8", "Early", 3000, NOVEMBER)

    with Session(engine) as session:
        november = period_boards(session, GAMES, named_season("2026-11"))
        october = period_boards(session, GAMES, named_season("2026-10"))

    assert courier_entries(november) == [(1, "Early", 3000), (2, "Speedy", 3500), (3, "Retro Speedlab AI", 3600)]
    assert courier_entries(october) == [(1, "Speedy", 2900), (2, "Retro Speedlab AI", 3600)]


def test_every_kept_run_joins_the_current_season() -> None:
    with Session(engine) as session:
        for frames in (3000, 3200):
            run = VerifiedRun(game="comet_courier", version="1.0.0", frames=frames, inputs=bytes(frames))
            kept_best(session, run, "7", "Speedy")
        assert list(session.scalars(select(SeasonRun.frames).order_by(SeasonRun.id))) == [3000, 3200]
    current = month_of(utc_now().date()).name
    boards = client.get(f"/seasons/{current}").json()["boards"]
    entries = next(board for board in boards if board["game"] == "comet_courier")["entries"]
    assert [(entry["name"], entry["frames"]) for entry in entries] == [("Speedy", 3000)]


def test_a_finished_season_is_archived_once_and_stays_browsable() -> None:
    ran("comet_courier", "7", "Speedy", 3000, JANUARY_2030)

    with Session(engine) as session:
        assert archive_finished_season(session, GAMES, NOVEMBER) is None
        assert archive_finished_season(session, GAMES, ARCHIVED_AT) == "2030-01"
        assert archive_finished_season(session, GAMES, ARCHIVED_AT) is None

    assert client.get("/seasons").json() == [month_of(utc_now().date()).name, "2030-01"]
    season = client.get("/seasons/2030-01").json()
    assert (season["starts"], season["ends"]) == ("2030-01-01T00:00:00Z", "2030-02-01T00:00:00Z")
    assert [board["game"] for board in season["boards"]] == ["blinkwisp", "comet_courier", "zenith_rush"]
    assert season["boards"][1]["entries"][0]["name"] == "Speedy"
    assert client.get("/seasons/2029-12").status_code == 404
    assert client.get("/seasons/2030-13").status_code == 422


def test_a_finished_season_credits_its_champion_by_name_and_the_current_season_nobody() -> None:
    ran("comet_courier", "7", "Speedy", 3000, JANUARY_2030)
    ran("blinkwisp", "7", "Speedy", 4000, JANUARY_2030)
    ran("zenith_rush", "8", "Early", 5000, JANUARY_2030)
    with Session(engine) as session:
        archive_finished_season(session, GAMES, ARCHIVED_AT)

    champion = client.get("/seasons/2030-01").json()["champion"]
    current = client.get(f"/seasons/{month_of(utc_now().date()).name}").json()

    assert champion == {"name": "Speedy", "won": 2, "boards": 3, "theme": None}
    assert current["champion"] is None


@pytest.mark.parametrize("leaves", ["hides", "deletes"])
def test_only_the_player_who_leaves_is_anonymised_in_an_archived_season_even_beside_a_namesake(leaves: str) -> None:
    ran("comet_courier", "7", "Sam", 3000, JANUARY_2030)
    ran("comet_courier", "8", "Sam", 3100, JANUARY_2030)
    with Session(engine) as session:
        session.execute(delete(Player).where(Player.discord_id.in_(("7", "8"))))
        archive_finished_season(session, GAMES, ARCHIVED_AT)
        player = Player(discord_id="7", name="Sam", avatar=None, show_name=True, analytics=False, last_seen=utc_now())
        session.add(player)
        session.commit()
        if leaves == "hides":
            chosen(session, player, PlayerChoices(show_name=False, analytics=False))
        else:
            forgotten(session, player)
        session.commit()

    season = client.get("/seasons/2030-01").json()
    entries = next(board for board in season["boards"] if board["game"] == "comet_courier")["entries"]
    assert [(entry["name"], entry["frames"]) for entry in entries] == [("Anonymous", 3000), ("Sam", 3100)]


def test_the_weekly_challenge_walks_through_the_collection_in_order_one_iso_week_at_a_time() -> None:
    weeks = [date(2026, 11, 23), date(2026, 11, 29), date(2026, 11, 30), date(2026, 12, 7), date(2026, 12, 14)]
    assert [challenge_game(GAMES, week_of(day)).number for day in weeks] == [1, 1, 2, 3, 1]
    assert [week_of(day).name for day in (date(2026, 11, 26), date(2027, 1, 1), date(2027, 1, 4))] == [
        "2026-W48",
        "2026-W53",
        "2027-W01",
    ]


def test_the_week_starts_with_a_shout_out_for_last_weeks_fastest_human_and_the_new_challenge(
    published: respx.MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    ai_won(3600)
    ran("comet_courier", "7", "Speedy", 3300, datetime(2026, 11, 28, tzinfo=UTC))
    ran("comet_courier", "8", "Late", 3000, MONDAY_AFTER_FIRST_WEEK)
    posts = published.post(NEWS_URL).respond(200, json={"id": "1"})
    monkeypatch.setattr(herald, "utc_now", lambda: MONDAY_AFTER_FIRST_WEEK)

    asyncio.run(herald.check_seasons(SETTINGS, "900"))
    asyncio.run(herald.check_seasons(SETTINGS, "900"))

    embeds = [call.request.read().decode() for call in posts.calls]
    assert len(embeds) == 2
    assert "Weekly challenge winner: Speedy" in embeds[0] and "0:55.00" in embeds[0] and "beats the AI" in embeds[0]
    assert "Weekly challenge: Blinkwisp" in embeds[1] and "has not beaten it yet" in embeds[1]


def test_the_player_who_won_the_most_boards_of_a_finished_season_is_crowned_once_with_the_champion_role(
    published: respx.MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    ran("comet_courier", "7", "Speedy", 3000, JANUARY_2030)
    ran("blinkwisp", "7", "Speedy", 4000, JANUARY_2030)
    ran("zenith_rush", "8", "Early", 5000, datetime(2030, 1, 2, tzinfo=UTC))
    ran("comet_courier", "8", "Early", 3100, JANUARY_2030)
    ran("comet_courier", "detached-ab", "Anonymous", 2000, JANUARY_2030)
    ran("comet_courier", "9", "Late", 1000, ARCHIVED_AT)
    roles = published.get(f"{DISCORD_API}/guilds/900/roles").respond(200, json=[{"id": "5", "name": "Other"}])
    created = published.post(f"{DISCORD_API}/guilds/900/roles").respond(200, json={"id": "950"})
    granted = published.put(f"{DISCORD_API}/guilds/900/members/7/roles/950").respond(204)
    posts = published.post(NEWS_URL).respond(200, json={"id": "1"})
    monkeypatch.setattr(herald, "utc_now", lambda: ARCHIVED_AT)
    monkeypatch.setattr(herald, "announce_challenge", lambda discord, challenge: asyncio.sleep(0))

    asyncio.run(herald.check_seasons(SETTINGS, "900"))
    asyncio.run(herald.check_seasons(SETTINGS, "900"))

    assert (roles.call_count, created.call_count, granted.call_count) == (1, 1, 1)
    assert json.loads(created.calls[0].request.read())["name"] == herald.CHAMPION_ROLE
    embeds = [json.loads(call.request.read())["embeds"][0] for call in posts.calls]
    assert [embed["title"] for embed in embeds] == ["🏆 Season champion of January 2030: Speedy"]
    assert embeds[0]["description"].startswith("Speedy won 2 of the season's 3 boards: Comet Courier and Blinkwisp.")
    assert embeds[0]["description"].endswith(herald.THEME_INVITATION)


def test_a_season_without_human_runs_crowns_nobody(
    published: respx.MockRouter, monkeypatch: pytest.MonkeyPatch
) -> None:
    posts = published.post(NEWS_URL).respond(200, json={"id": "1"})
    monkeypatch.setattr(herald, "utc_now", lambda: ARCHIVED_AT)
    monkeypatch.setattr(herald, "announce_challenge", lambda discord, challenge: asyncio.sleep(0))

    asyncio.run(herald.check_seasons(SETTINGS, "900"))

    assert posts.call_count == 0


def signed_in_as(mock: respx.MockRouter, discord_id: str) -> TestClient:
    mock.post(TOKEN_URL).respond(200, json={"access_token": "token"})
    mock.get(USER_URL).respond(200, json={"id": discord_id, "username": "p", "global_name": "P", "avatar": None})
    player, _ = signed_in(f"{WWW}/boards")
    return player


def test_only_a_finished_seasons_champion_picks_the_bonus_levels_theme_once_from_the_offered_themes(
    published: respx.MockRouter,
) -> None:
    ran("comet_courier", "7", "Speedy", 3000, JANUARY_2030)
    ran("zenith_rush", "8", "Early", 5000, datetime(2030, 1, 2, tzinfo=UTC))
    ran("blinkwisp", "7", "Speedy", 4000, JANUARY_2030)
    with Session(engine) as session:
        archive_finished_season(session, GAMES, ARCHIVED_AT)
    themes = client.get("/seasons/themes").json()
    pick = {"theme": themes[0]}
    current = month_of(utc_now().date()).name

    assert len(themes) >= 2
    assert signed_in_as(published, "8").get("/players/me").json()["theme_to_pick"] is None
    assert browser().put("/seasons/2030-01/theme", json=pick, headers=SAME_SITE).status_code == 401
    assert signed_in_as(published, "8").put("/seasons/2030-01/theme", json=pick, headers=SAME_SITE).status_code == 403
    champion = signed_in_as(published, "7")
    assert champion.put(f"/seasons/{current}/theme", json=pick, headers=SAME_SITE).status_code == 404
    assert champion.put("/seasons/2030-01/theme", json={"theme": "Anything"}, headers=SAME_SITE).status_code == 422
    assert client.get("/seasons/2030-01").json()["champion"]["theme"] is None
    assert champion.get("/players/me").json()["theme_to_pick"] == "2030-01"

    picked = champion.put("/seasons/2030-01/theme", json=pick, headers=SAME_SITE)
    again = champion.put("/seasons/2030-01/theme", json={"theme": themes[1]}, headers=SAME_SITE)

    assert picked.status_code == 200 and picked.json()["theme"] == themes[0]
    assert again.status_code == 409
    assert client.get("/seasons/2030-01").json()["champion"]["theme"] == themes[0]
    assert champion.get("/players/me").json()["theme_to_pick"] is None

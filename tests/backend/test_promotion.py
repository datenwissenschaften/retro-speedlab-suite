import asyncio
import json
import os
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from nacl.signing import SigningKey
from sqlalchemy import delete
from sqlalchemy.orm import Session

from retrospeedlab.backend.database import engine, utc_now
from retrospeedlab.backend.engagement.settings import ENGAGEMENT
from retrospeedlab.backend.narration.line import Refusal, writing_limit
from retrospeedlab.backend.promotion import desk as desking
from retrospeedlab.backend.promotion import publisher as publishing
from retrospeedlab.backend.promotion.copy import (
    CAPTION_LIMIT,
    HOOK_LIMIT,
    TITLE_LIMIT,
    PostCopy,
    ShortCopy,
    ShortVariant,
    checked_post,
    checked_short,
)
from retrospeedlab.backend.promotion.dimensions import CTA, LENGTH, LONG_POST, MEDIA, SHORT_POST, TAGS
from retrospeedlab.backend.promotion.dimensions import HOOK as OPENING
from retrospeedlab.backend.promotion.drafts import (
    APPROVED,
    FAILED,
    PUBLISHED,
    PUBLISHING,
    PromotionDraft,
    has_room,
    next_variant,
)
from retrospeedlab.backend.promotion.event import RECORD, WEEKLY, WON, Footage, PromotionEvent, Soundtrack
from retrospeedlab.backend.promotion.facts import moment_events
from retrospeedlab.backend.promotion.networks.posted import Posted
from retrospeedlab.backend.promotion.payloads import draft_payload
from retrospeedlab.backend.promotion.publisher import Publisher
from retrospeedlab.backend.promotion.review import InvalidSignature, verify
from retrospeedlab.backend.promotion.router import interactions_router
from retrospeedlab.backend.promotion.schedule import PromotionSchedule
from retrospeedlab.backend.promotion.settings import (
    BLUESKY,
    SETTINGS_FILE,
    YOUTUBE,
    PromotionSettings,
    promotion_file,
    promotion_setup,
)
from retrospeedlab.backend.promotion.short.hud import hud_of, windows
from retrospeedlab.backend.promotion.short.timeline import (
    CAPTION,
    FLASH_SECONDS,
    HOLD_SECONDS,
    HOOK,
    HOOK_SECONDS,
    Cut,
    beat_of,
    cues,
)
from retrospeedlab.backend.promotion.shorts import ShortParts, prune_renders, short_parts
from retrospeedlab.backend.promotion.style import checked
from retrospeedlab.backend.promotion.writer import POSTS, Writer, post_prompt
from retrospeedlab.backend.promotion.writer import SHORT as SHORT_PROMPT
from tests.backend.moments import IDLE, moment

FACTS = "- Level: Stage 5\n- New level time: 22.48 s\n- Time saved: 8.64 s (about 8.6 s)"
APPROVER = "424242424242424242"
TOLERANCE = 1e-9
SIGNER = SigningKey.generate()
SETTINGS = PromotionSettings(
    anthropic_key="key",
    channel="promotion",
    public_key=SIGNER.verify_key.encode().hex(),
    approver=APPROVER,
    bluesky_autopublish=True,
    channels={
        BLUESKY: {"handle": "retrospeedlab", "app_password": "secret"},
        YOUTUBE: {"client_id": "client", "client_secret": "secret", "refresh_token": "refresh"},
    },
)
SHORT = ShortCopy(
    variants=[
        ShortVariant(title="8.6 s gone from Stage 5", hook="The AI cut 8.6 s from Stage 5"),
        ShortVariant(title="Can you beat 22.48 s?", hook="Can you beat the AI's 22.48 s?"),
    ],
    description="The AI cut Stage 5 to 22.48 s.",
    start="Stage 5. Go.",
    chase="Time to beat: 22.48 s",
    finish="8.64 s faster",
)

CHALLENGE = {OPENING: "challenge"}
POST = {OPENING: "number", LENGTH: "short", MEDIA: "image", TAGS: "core", CTA: "none"}
SOUNDTRACK = Soundtrack(Path("music.m4a"), 0.0, 130.0)
RUN_FOOTAGE = Footage(Path("run.mp4"), 504.27, 480.0, True, "Comet Courier", None)


@pytest.fixture(autouse=True)
def no_drafts() -> None:
    with Session(engine) as session:
        session.execute(delete(PromotionSchedule))
        session.execute(delete(PromotionDraft))
        session.commit()


def stored(channel: str, kind: str, status: str) -> int:
    with Session(engine) as session:
        draft = PromotionDraft(
            event=f"{kind}:{channel}:{utc_now().timestamp()}:{status}",
            kind=kind,
            game="comet_courier",
            channel=channel,
            variant=0,
            variants=[{"text": "Stage 5 in 22.48 s."}],
            facts=[],
            link="https://site/progress",
            media=None,
            status=status,
        )
        session.add(draft)
        session.commit()
        return draft.id


def test_a_draft_with_an_invented_number_is_rejected() -> None:
    assert checked("Stage 5 is now 22.48 s, 8.6 s faster.", FACTS, 100)
    with pytest.raises(Refusal, match="numbers"):
        checked("Stage 5 is now 21.9 s.", FACTS, 100)


@pytest.mark.parametrize("text", ["Let's dive in: Stage 5 in 22.48 s.", "A real game-changer on Stage 5."])
def test_a_draft_with_a_banned_phrase_is_rejected(text: str) -> None:
    with pytest.raises(Refusal, match="banned"):
        checked(text, FACTS, 100)


def test_a_draft_with_hashtags_links_or_an_exclamation_chain_is_rejected() -> None:
    for text in ("Stage 5 #speedrun", "See https://x.y", "Stage 5!!"):
        with pytest.raises(Refusal):
            checked(text, FACTS, 100)


def test_a_post_follows_its_hook_and_length_and_passes_the_facts() -> None:
    good = PostCopy(bluesky="22.48 s on Stage 5. The AI cut 8.6 s.")
    assert checked_post(good, FACTS, POST) == good
    question = {**POST, OPENING: "question"}
    assert checked_post(PostCopy(bluesky="Can you beat 22.48 s? The AI did Stage 5."), FACTS, question)
    long = {**POST, LENGTH: "long"}
    for text, dimensions in (
        ("Stage 5 falls to 22.48 s.", POST),
        ("22.48 s. Can you beat it?", question),
        ("22.48 s on Stage 5.", long),
        ("22.48 s on Stage 5" + " and then some" * 20 + ".", POST),
        ("22.48 s on Stage 5" + " and then some" * 20 + ".", long),
    ):
        with pytest.raises(Refusal):
            checked_post(PostCopy(bluesky=text), FACTS, dimensions)
    assert SHORT_POST < LONG_POST
    with pytest.raises(Refusal):
        checked_short(SHORT.model_copy(update={"finish": "9.1 s faster"}), FACTS, CHALLENGE)


def test_a_refused_post_is_written_again_with_the_reason_and_its_length(monkeypatch: pytest.MonkeyPatch) -> None:
    writer = Writer("key", "games.example.com")
    texts = iter(["22.48 s on Stage 5" + " and then some" * 8 + ".", "22.48 s on Stage 5."])
    prompts: list[str] = []

    async def written(_: str, prompt: str, __: type[PostCopy]) -> PostCopy:
        prompts.append(prompt)
        return PostCopy(bluesky=next(texts))

    monkeypatch.setattr(writer, "written", written)
    event = PromotionEvent("record:stage:5:22.480", RECORD, "stage", FACTS.split("\n"), "https://site", None)

    assert asyncio.run(writer.post(event, POST)).bluesky == "22.48 s on Stage 5."
    assert f"refused: A short post has 1 to {SHORT_POST} characters, not 131." in prompts[1]
    assert prompts[1].startswith(prompts[0])


def test_a_short_names_the_ai_and_never_reads_a_saved_time_as_lost() -> None:
    assert checked_short(SHORT, FACTS, CHALLENGE) == SHORT
    for update in ({"finish": "Lost 8.64 s"}, {"chase": "Time to beat: 22.48"}):
        with pytest.raises(Refusal):
            checked_short(SHORT.model_copy(update=update), FACTS, CHALLENGE)
    clock_facts = f"{FACTS}\n- Full run from power-on: 1:41.33"
    assert checked_short(
        SHORT.model_copy(update={"finish": "1:41.33, new Stage 5 record"}), clock_facts, CHALLENGE
    ).finish == ("1:41.33, new Stage 5 record")
    unnamed = [ShortVariant(title="Stage 5", hook="8.6 s gone from Stage 5"), SHORT.variants[1]]
    with pytest.raises(Refusal):
        checked_short(SHORT.model_copy(update={"variants": unnamed}), FACTS, CHALLENGE)


def test_both_hooks_of_a_short_follow_the_hook_style_the_learner_drew() -> None:
    numbers = [
        ShortVariant(title="8.6 s gone from Stage 5", hook="8.6 s cut by the AI on Stage 5"),
        ShortVariant(title="Can you beat 22.48 s?", hook="22.48 s: the AI's new Stage 5"),
    ]
    assert checked_short(SHORT.model_copy(update={"variants": numbers}), FACTS, {OPENING: "number"})
    with pytest.raises(Refusal, match="number-first"):
        checked_short(SHORT, FACTS, {OPENING: "number"})
    with pytest.raises(Refusal, match="question"):
        checked_short(SHORT, FACTS, {OPENING: "question"})


@pytest.mark.parametrize(
    "text",
    [
        "Retro Speedlab, an AI that designs its own 8-bit games, cut Stage 5 to 22.48 s.",
        "Retro Speedlab is an AI and it cut Stage 5 to 22.48 s.",
        "The speedrun AI that designed Stage 5 cut it to 22.48 s.",
        "An AI designs 8-bit games and speedruns them: Stage 5 in 22.48 s.",
        "Retro AI cuts 8.6 s off Stage 5",
    ],
)
def test_a_draft_never_lets_one_ai_both_design_and_speedrun(text: str) -> None:
    with pytest.raises(Refusal):
        checked(text, FACTS, 100)


def test_a_draft_names_the_speedrun_ai_and_the_ai_game_designer_apart() -> None:
    facts = f"{FACTS}\n- Game: Quilt Night, one of the 24 original 8-bit RetroSpeedLab24 games"
    text = "The speedrun AI cut 8.64 s off Stage 5, one of the 24 RetroSpeedLab24 games an AI designed."
    assert checked(text, facts, 200) == text
    assert "not an AI" in SHORT_PROMPT and "Two separate AIs" in POSTS


def test_the_prompts_ask_for_less_than_the_limits_the_drafts_are_checked_against() -> None:
    for limit in (TITLE_LIMIT, HOOK_LIMIT, CAPTION_LIMIT):
        assert f"at most {limit} characters" not in SHORT_PROMPT
        assert f"at most {writing_limit(limit)} characters" in SHORT_PROMPT
    rules = post_prompt(FACTS, {**POST, LENGTH: "long"})
    assert rules.startswith(f"Facts:\n{FACTS}\n\nRules:\n") and f"{writing_limit(LONG_POST)} characters" in rules
    assert "rules after the facts" in POSTS


def test_a_level_record_and_a_first_clear_become_events() -> None:
    before = moment(2, 30.0, None, IDLE)
    faster = replace(before, level_seconds={"Level 1": 60.5})
    events = moment_events(before, faster, None, Path("/videos/games"), "https://site")
    assert [event.kind for event in events] == [RECORD]
    assert events[0].footage is not None and events[0].footage.video == Path(
        "/videos/games/pixel-pilgrim/1/levels/1.mp4"
    )
    assert "Time saved: 1.50 s (about 1.5 s)" in events[0].facts
    assert "New level time: 1:00.50" in events[0].facts
    assert events[0].footage.saved == pytest.approx(1.5)
    assert any("designed by a separate AI game designer" in fact for fact in events[0].facts)
    assert any("speedrun AI" in fact for fact in events[0].facts)
    slower = replace(before, level_seconds={"Level 1": 61.9})
    assert moment_events(before, slower, None, Path("/videos"), "https://site") == []


def test_promotion_stays_off_and_names_what_is_missing() -> None:
    setup = promotion_setup({"ANTHROPIC_API_KEY": "key"}, True, promotion_file(SETTINGS_FILE))
    assert setup.settings is None
    assert "DISCORD_PUBLIC_KEY" in setup.missing and "BLUESKY_APP_PASSWORD" in setup.missing


def test_each_network_takes_two_posts_a_day_plus_the_weekly_recap() -> None:
    with Session(engine) as session:
        assert has_room(session, BLUESKY, RECORD, utc_now())
    stored(BLUESKY, RECORD, APPROVED)
    stored(BLUESKY, RECORD, PUBLISHED)
    with Session(engine) as session:
        assert not has_room(session, BLUESKY, RECORD, utc_now())
        assert has_room(session, BLUESKY, WEEKLY, utc_now())
        assert has_room(session, YOUTUBE, RECORD, utc_now())
        assert has_room(session, BLUESKY, RECORD, utc_now() + timedelta(days=1, minutes=1))


def test_variants_rotate_per_network() -> None:
    with Session(engine) as session:
        assert next_variant(session, BLUESKY, 2) == 0
    stored(BLUESKY, RECORD, APPROVED)
    with Session(engine) as session:
        assert next_variant(session, BLUESKY, 2) == 1
        assert next_variant(session, YOUTUBE, 2) == 0


def test_the_signature_check_accepts_only_discords_signature() -> None:
    body = b'{"type":1}'
    signature = SIGNER.sign(b"1700000000" + body).signature.hex()
    verify(SETTINGS.public_key, signature, "1700000000", body)
    with pytest.raises(InvalidSignature):
        verify(SETTINGS.public_key, signature, "1700000001", body)
    with pytest.raises(InvalidSignature):
        verify(SETTINGS.public_key, "zz", "1700000000", body)


def clicked(client: TestClient, interaction: dict, timestamp: str) -> dict:
    body = json.dumps(interaction).encode()
    signature = SIGNER.sign(timestamp.encode() + body).signature.hex()
    headers = {"X-Signature-Ed25519": signature, "X-Signature-Timestamp": timestamp}
    response = client.post("/promotion/interactions", content=body, headers=headers)
    assert response.status_code == 200
    return response.json()


def test_discord_interactions_are_signed_and_refuse_unknown_buttons() -> None:
    app = FastAPI()
    app.include_router(interactions_router(SETTINGS, None))
    client = TestClient(app)
    unknown = json.dumps({"type": 3, "member": {"user": {"id": APPROVER}}, "data": {"custom_id": "promotion:x:1"}})

    assert clicked(client, {"type": 1}, "1") == {"type": 1}
    assert (
        client.post(
            "/promotion/interactions",
            content=b"{}",
            headers={"X-Signature-Ed25519": "00", "X-Signature-Timestamp": "1"},
        ).status_code
        == 401
    )
    headers = {
        "X-Signature-Ed25519": SIGNER.sign(b"1" + unknown.encode()).signature.hex(),
        "X-Signature-Timestamp": "1",
    }
    assert client.post("/promotion/interactions", content=unknown, headers=headers).status_code == 400


async def refused(*_: object) -> None:
    raise Refusal("The draft is longer than 44 characters")


def made_parts(game: str) -> ShortParts:
    return ShortParts(hud_of(game), SOUNDTRACK)


def promoted_drafts(
    monkeypatch: pytest.MonkeyPatch, parts: object, short: object, effects: bool, settings: PromotionSettings
) -> list[tuple[str, str, bool]]:
    async def recorded(_: Footage) -> bool:
        return True

    async def post(_: PromotionEvent, dimensions: dict[str, str]) -> PostCopy:
        assert set(dimensions) == {OPENING, LENGTH, MEDIA, TAGS, CTA}
        return PostCopy(bluesky="8:24.27 and Comet Courier is won.")

    monkeypatch.setattr(desking, "recorded", recorded)
    monkeypatch.setattr(desking, "short_parts", parts)
    monkeypatch.setattr(desking, "make_short", short)
    monkeypatch.setattr(desking, "has_effects", lambda video: video == RUN_FOOTAGE.video and effects)
    desk = desking.PromotionDesk(settings, "games.example.com", Path("media"), ENGAGEMENT)
    monkeypatch.setattr(desk.writer, "post", post)
    event = PromotionEvent(
        "won:comet_courier", WON, "comet_courier", ["Run time: 8:24.27"], "https://site", RUN_FOOTAGE
    )

    asyncio.run(desk.promote(event))

    with Session(engine) as session:
        return [
            (draft.channel, draft.status, session.get(PromotionSchedule, draft.id) is not None)
            for draft in session.query(PromotionDraft).all()
        ]


def test_a_bluesky_post_skips_review_and_is_scheduled_with_its_dimensions(monkeypatch: pytest.MonkeyPatch) -> None:
    assert promoted_drafts(monkeypatch, made_parts, refused, True, SETTINGS) == [(BLUESKY, APPROVED, True)]
    with Session(engine) as session:
        draft = session.query(PromotionDraft).one()
        assert draft.copy["text"] == "8:24.27 and Comet Courier is won."
        assert set(draft.copy["dimensions"]) == {OPENING, LENGTH, MEDIA, TAGS, CTA}
        assert draft.copy["dimensions"][MEDIA] in ("image", "link")
        assert draft_payload(draft)["copy"]["dimensions"] == draft.copy["dimensions"]


def test_the_kill_switch_stops_bluesky_drafts(monkeypatch: pytest.MonkeyPatch) -> None:
    stopped = replace(SETTINGS, bluesky_autopublish=False)
    assert stopped.drafted == [YOUTUBE]
    assert replace(SETTINGS, channels={}).drafted == []
    assert promoted_drafts(monkeypatch, made_parts, refused, True, stopped) == []
    assert promotion_file(SETTINGS_FILE).bluesky.autopublish


def test_footage_without_an_effects_stream_gets_no_short_but_the_post(monkeypatch: pytest.MonkeyPatch) -> None:
    async def unwanted(*_: object) -> None:
        raise AssertionError("A video without an effects stream must not become a Short")

    assert promoted_drafts(monkeypatch, made_parts, unwanted, False, SETTINGS) == [(BLUESKY, APPROVED, True)]


def test_a_short_that_cannot_be_made_still_leaves_the_post(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(Refusal, match="No in-game timer layout"):
        short_parts("unknown_game")
    with pytest.raises(Refusal, match="names no game"):
        short_parts(None)

    async def unwanted(*_: object) -> None:
        raise AssertionError("A Short without its music must not be made")

    assert promoted_drafts(monkeypatch, short_parts, unwanted, True, SETTINGS) == [(BLUESKY, APPROVED, True)]


def test_publishing_is_idempotent(monkeypatch: pytest.MonkeyPatch) -> None:
    sends: list[int] = []

    async def sent(_: PromotionSettings, __: Session, draft: PromotionDraft) -> Posted:
        sends.append(draft.id)
        return Posted("at://post/1", "https://bsky.app/profile/retrospeedlab/post/1")

    monkeypatch.setattr(publishing, "sent", sent)
    draft = stored(BLUESKY, RECORD, APPROVED)
    publisher = Publisher(SETTINGS)
    asyncio.run(publisher.publish(draft))
    asyncio.run(publisher.publish(draft))
    with Session(engine) as session:
        assert session.get_one(PromotionDraft, draft).status == PUBLISHED
    assert sends == [draft]


def test_captions_follow_the_level_and_land_on_the_finish_frame() -> None:
    cut = Cut(start=117.8, end=136.2, level_start=129.8, final=True)
    beat = beat_of(cut, 130.0)
    hook, start, chase, finish = cues(SHORT, SHORT.variants[0], cut, beat)
    assert (hook.style, hook.start, hook.end) == (HOOK, 0.0, beat.snapped(HOOK_SECONDS))
    assert start.style == CAPTION and start.start == pytest.approx(beat.snapped(FLASH_SECONDS + 12.0))
    assert start.end <= chase.start + TOLERANCE and chase.end <= finish.start + TOLERANCE
    assert (finish.start, finish.end) == (pytest.approx(cut.finish_at), pytest.approx(cut.total))
    assert cut.total == pytest.approx(FLASH_SECONDS + cut.body + HOLD_SECONDS)


def test_timer_masks_follow_the_level_boundaries() -> None:
    hud = hud_of("comet_courier")
    won = windows(hud, Cut(start=117.8, end=136.2, level_start=129.8, final=True))
    assert won and all(window[1] < 136.2 - 1 for _, window in won)
    record = windows(hud, Cut(start=0.0, end=22.5, level_start=0.0, final=False))
    assert max(window[1] for _, window in record) > 22.5
    with pytest.raises(ValueError, match="timer layout"):
        hud_of("unknown_game")


def test_a_fusehop_short_hides_the_hud_clock_and_the_mine_split() -> None:
    hud = hud_of("fusehop")
    assert any(x <= 168 and x + width >= 210 and y <= 5 and y + height >= 13 for x, y, width, height in hud.always)
    record = windows(hud, Cut(start=40.0, end=73.7, level_start=40.0, final=False))
    split = [(box, window) for box, window in record if window[1] > 73.7]
    assert [box[1] for box, _ in split] == [126] and split[0][1][0] < 73.7 - 40 / 60


def test_a_goose_joust_short_hides_the_hud_clock_the_arena_split_and_the_intro_time() -> None:
    hud = hud_of("goose_joust")
    assert any(x <= 177 and x + width >= 251 and y <= 3 and y + height >= 10 for x, y, width, height in hud.always)
    record = windows(hud, Cut(start=40.0, end=73.7, level_start=40.0, final=False))
    split = [(box, window) for box, window in record if window[1] > 73.7]
    assert [box[1] for box, _ in split] == [94] and split[0][1][0] < 73.7 - 110 / 60
    intro = [box[1] for box, window in record if window[0] <= 40.0 and 40.0 + 120 / 60 < window[1] < 73.7]
    assert intro == [170]


def test_a_milkhop_short_hides_the_hud_clock_and_the_round_split() -> None:
    hud = hud_of("milkhop")
    assert any(x <= 212 and x + width >= 256 and y <= 4 and y + height >= 12 for x, y, width, height in hud.always)
    record = windows(hud, Cut(start=40.0, end=73.7, level_start=40.0, final=False))
    split = [(box, window) for box, window in record if window[1] > 73.7]
    assert [box[1] for box, _ in split] == [122] and split[0][1][0] < 73.7 - 80 / 60
    assert split[0][0][0] <= 37 and split[0][0][0] + split[0][0][2] >= 217


def test_a_tiltknight_short_hides_the_hud_clock_and_the_lift_split() -> None:
    hud = hud_of("tiltknight")
    assert any(x <= 119 and x + width >= 166 and y <= 5 and y + height >= 13 for x, y, width, height in hud.always)
    record = windows(hud, Cut(start=40.0, end=73.7, level_start=40.0, final=False))
    split = [(box, window) for box, window in record if window[1] > 73.7]
    assert [box[1] for box, _ in split] == [150] and split[0][1][0] < 73.7 - 70 / 60
    assert split[0][0][0] <= 99 and split[0][0][0] + split[0][0][2] >= 146


def test_a_windrung_short_hides_the_hud_clock_and_the_sky_split() -> None:
    hud = hud_of("windrung")
    assert any(x <= 139 and x + width >= 187 and y <= 5 and y + height >= 13 for x, y, width, height in hud.always)
    assert all(x + width <= 214 for x, _, width, _ in hud.always)
    record = windows(hud, Cut(start=40.0, end=73.7, level_start=40.0, final=False))
    split = [(box, window) for box, window in record if window[1] > 73.7]
    assert [box[1] for box, _ in split] == [126] and split[0][1][0] < 73.7 - 45 / 60
    assert split[0][0][0] <= 58 and split[0][0][0] + split[0][0][2] >= 184


def test_a_duskstep_short_hides_the_hud_clock_and_the_route_split() -> None:
    hud = hud_of("duskstep")
    assert any(x <= 206 and x + width >= 254 and y <= 4 and y + height >= 12 for x, y, width, height in hud.always)
    assert all(x > 200 for x, _, _, _ in hud.always)
    record = windows(hud, Cut(start=40.0, end=96.0, level_start=40.0, final=False))
    split = [(box, window) for box, window in record if window[1] > 96.0]
    assert [box[1] for box, _ in split] == [124] and split[0][1][0] < 96.0 - 80 / 60
    assert split[0][0][0] <= 39 and split[0][0][0] + split[0][0][2] >= 219


def rendered_for(media: Path, name: str, status: str | None, hours_old: float) -> Path:
    folder = media / name
    folder.mkdir(parents=True)
    (folder / "short.mp4").write_bytes(b"short")
    if status is not None:
        with Session(engine) as session:
            draft = PromotionDraft(
                event=name,
                kind=RECORD,
                game="comet_courier",
                channel=YOUTUBE,
                variant=0,
                variants=[{"title": "Stage 5 in 22.48 s."}],
                facts=[],
                link="https://site/progress",
                media=str(folder / "short.mp4"),
                status=status,
            )
            session.add(draft)
            session.commit()
    stamp = (utc_now() - timedelta(hours=hours_old)).timestamp()
    os.utime(folder, (stamp, stamp))
    return folder


def test_a_render_is_removed_once_no_open_draft_needs_it(tmp_path: Path) -> None:
    media = tmp_path / "promotion"
    waiting = rendered_for(media, "record-a", PUBLISHING, 72)
    queued = rendered_for(media, "record-b", APPROVED, 72)
    published = rendered_for(media, "record-c", PUBLISHED, 72)
    failed = rendered_for(media, "record-d", FAILED, 72)
    orphaned = rendered_for(media, "record-e", None, 72)
    rendering = rendered_for(media, "record-f", None, 1)

    prune_renders(media, utc_now())

    assert sorted(media.iterdir()) == [waiting, queued, rendering]
    assert not published.exists() and not failed.exists() and not orphaned.exists()


def test_nothing_is_pruned_before_the_first_render(tmp_path: Path) -> None:
    prune_renders(tmp_path / "promotion", utc_now())

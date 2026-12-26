import asyncio
import os
from collections.abc import AsyncIterator, Awaitable, Callable, Coroutine
from contextlib import asynccontextmanager
from functools import partial
from time import perf_counter

import sentry_sdk
import uvicorn
from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from loguru import logger
from sqlalchemy.orm import Session
from starlette.routing import Host

from retrospeedlab.addresses import GAMES_URL, STREAM_URL, WWW_URL

from .alerts.bugsink import BugsinkAlerts
from .alerts.gather import Gatherer
from .alerts.router import router as alerts_router
from .alerts.rules import ALERTS
from .alerts.watch import AlertWatch, watch_alerts
from .articles.metrics import measure_articles
from .articles.publisher import publish_articles
from .articles.router import articles_router
from .autonomy.router import router as autonomy_router
from .autonomy.switch import set_up_switch
from .badges.herald import watch_badges
from .chat_commands.router import router as chat_router
from .commentary.chat_relay import ChatRelay
from .commentary.commentator import Commentator
from .config import (
    APP_VERSION,
    ARTICLE_KEYS,
    BADGES,
    BUGSINK_ALERTS_DSN,
    BUGSINK_API_BASE,
    BUGSINK_API_TOKEN,
    DISCORD,
    DISCORD_LOGIN,
    DISCORD_OWNER,
    KOFI_VERIFICATION_TOKEN,
    KUMA_WEBHOOK_TOKEN,
    OPENROUTER,
    ORACLE_FEED_KEY,
    OWNER,
    RESTREAM,
    SSO,
    STAGE,
    TWITCH,
    TWITCH_CHAT_CHANNEL,
    VIDEO_DIR,
)
from .database import Base, engine, utc_now
from .discord.owner import tell
from .discord.presence import BotPresence, stay_online
from .discord.records import RecordHerald
from .discord.sweep import sweep_regularly, tidies
from .engagement.router import router as engagement_router
from .engagement.settings import ENGAGEMENT
from .engagement.shipped import ship_regularly
from .games.router import router as games_router
from .games.story import render_intros_regularly
from .games.videos import prune_regularly
from .ghosts.router import router as ghosts_router
from .ghosts.store import forget_regularly
from .github.router import github_router
from .highscores.router import router as highscores_router
from .highscores.router import sign_in_router
from .highscores.saving import new_claims
from .hosts.external import Signals
from .hosts.router import admin_router
from .hosts.router import router as hosts_router
from .hosts.silence import SilenceWatch, watch_silence
from .hosts.stopped import StoppedUnitWatch, watch_stopped_units
from .kofi.router import kofi_router, thanks_router
from .kuma.router import kuma_router
from .lab_runs.router import router as lab_runs_router
from .lakehouse.lake import SERVED_SECONDS, LakeUnavailable
from .lakehouse.outbox import prune_events_regularly
from .lakehouse.router import router as lakehouse_router
from .live.router import commentary, overlay, perks, questions, store
from .live.router import router as live_router
from .maintainer.router import router as maintainer_router
from .narration.watcher import Observer, watch
from .oauth.router import oauth_router
from .oauth.session import OAuthSession
from .oauth.store import seed_refresh_token
from .observability import init_error_reporting
from .oracle.feed import SHOWN_ANSWERS, OracleFeed
from .oracle.router import oracle_router
from .perks.desk import Apply, PerkDesk
from .perks.emote_rain import rain_emotes
from .perks.game_pick import pick_game
from .perks.pick_prompt import PickPrompt
from .perks.rewards import EMOTE_RAIN, NAME_WORKER, PICK_GAME
from .perks.worker_names import name_worker
from .players.identity import player_sessions
from .players.router import players_router
from .predictions.desk import PredictionDesk
from .predictions.router import predict_router
from .promotion.metrics import measure_regularly
from .promotion.schedule import publish_regularly
from .promotion.service import PROMOTED
from .promotion.shorts import prune_renders_regularly
from .promotion.upload import upload_regularly
from .questions.answerer import Answerer
from .questions.desk import QuestionDesk
from .race_hour.herald import watch_race
from .race_hour.router import router as race_hour_router
from .ratings.router import router as ratings_router
from .recap.poster import recap_daily
from .recap.reactions import measure_recaps
from .releases.herald import ReleaseHerald
from .releases.router import releases_router
from .reports.router import router as reports_router
from .restream.grant import PROVIDER as RESTREAM_PROVIDER
from .restream.grant import restream_client
from .restream.title_keeper import TitleKeeper
from .rotation.router import router as rotation_router
from .seasons.herald import watch_seasons
from .seasons.router import router as seasons_router
from .security_headers import secure_headers
from .share.router import router as share_router
from .sso.gate import Gate
from .sso.router import sso_app
from .stall.watchdog import StallWatch, watch_stalls
from .tech_stack.router import router as tech_stack_router
from .tech_stack.traffic import traffic
from .twitch.channel_keeper import ChannelKeeper
from .twitch.chat_bridge import ChatBridge
from .twitch.chat_guard import ChatGuard
from .twitch.clip_router import clip_router
from .twitch.clips import ClipMaker
from .twitch.grant import twitch_client
from .twitch.redemptions import RedemptionFeed
from .twitch.rewards import ASK_REWARD, Reward
from .twitch.support import SupportFeed

DEVELOPMENT_STAGE = "development"
DEVELOPMENT_PORT = 9000
UNKNOWN_CLIENT = "-"
PREDICTION_FILE = "predictions/bet.json"
DEVELOPMENT = STAGE == DEVELOPMENT_STAGE
CRASHED = 1

init_error_reporting()
restream = OAuthSession(restream_client(RESTREAM)) if RESTREAM is not None else None
twitch = OAuthSession(twitch_client(TWITCH)) if TWITCH is not None else None
clips = ClipMaker(twitch, DISCORD) if twitch is not None else None
predictions = PredictionDesk(twitch, VIDEO_DIR / PREDICTION_FILE) if twitch is not None else None
releases = ReleaseHerald(DISCORD, GAMES_URL)
bugsink_alerts = BugsinkAlerts(BUGSINK_API_BASE, BUGSINK_API_TOKEN, BUGSINK_ALERTS_DSN)
presence = BotPresence()


def _observers() -> list[Observer]:
    observers: list[Observer] = []
    if RESTREAM is None or restream is None:
        logger.info(
            "Stream titles are off: set RESTREAM_CLIENT_ID, RESTREAM_CLIENT_SECRET, "
            "RESTREAM_REFRESH_TOKEN and RESTREAM_CHANNEL_IDS"
        )
    else:
        seed_refresh_token(RESTREAM_PROVIDER, RESTREAM.refresh_token)
        observers.append(TitleKeeper(restream, RESTREAM.channel_ids, OPENROUTER, ENGAGEMENT).observe)
    if twitch is None or clips is None:
        logger.info("Twitch category, tags and bio are off: set TWITCH_CLIENT_ID and TWITCH_CLIENT_SECRET")
    else:
        observers.append(ChannelKeeper(twitch, ENGAGEMENT).observe)
        observers.append(clips.observe)
        observers.append(ChatGuard(twitch).observe)
    if DISCORD is None:
        logger.info("Discord posts are off: set DISCORD_BOT_TOKEN and the DISCORD_* channels and roles")
    else:
        observers.append(RecordHerald(DISCORD, f"{WWW_URL}/progress").observe)
    if OPENROUTER is None:
        logger.info("Live commentary and chat are off: set OPENROUTER_API_KEY and OPENROUTER_MODEL")
    else:
        observers.append(Commentator(OPENROUTER, commentary, ChatRelay(), ENGAGEMENT).observe)
    if PROMOTED is not None:
        observers.append(PROMOTED.scout.observe)
    return observers


def _promotion_runs() -> list[Coroutine[None, None, None]]:
    if PROMOTED is None:
        return []
    scout = PROMOTED.scout
    return [
        PROMOTED.desk.run(),
        scout.watch_new_games(),
        scout.recap_weekly(),
        scout.catch_up_shorts(),
        measure_regularly(PROMOTED.settings),
        publish_regularly(PROMOTED.publisher),
        upload_regularly(PROMOTED.uploader),
        prune_renders_regularly(PROMOTED.desk.media),
        publish_articles(ARTICLE_KEYS, PROMOTED.desk.critic),
    ]


def _chat_bridge() -> ChatBridge | None:
    if twitch is None or DISCORD is None or TWITCH_CHAT_CHANNEL is None:
        logger.info(
            "The Twitch chat bridge is off: set DISCORD_TWITCH_CHAT_CHANNEL with the Discord bot and TWITCH_CLIENT_ID"
        )
        return None
    return ChatBridge(twitch, DISCORD.token, TWITCH_CHAT_CHANNEL, DISCORD_OWNER)


def _silence_runs() -> list[Coroutine[None, None, None]]:
    if DISCORD is None:
        logger.warning("Server silence and stopped unit alerts are off: set the Discord bot")
        return []
    return [
        watch_silence(SilenceWatch(ALERTS.rules.host_silent, DISCORD.token, DISCORD_OWNER, utc_now())),
        watch_stopped_units(StoppedUnitWatch(ALERTS.rules.unit_stopped, DISCORD.token, DISCORD_OWNER)),
    ]


def _redemption_runs(chat: ChatBridge | None) -> list[Coroutine[None, None, None]]:
    if twitch is None:
        logger.info("Channel point rewards are off: set TWITCH_CLIENT_ID and TWITCH_CLIENT_SECRET")
        return []
    served: dict[Reward, Apply] = {
        NAME_WORKER: partial(name_worker, perks),
        PICK_GAME: partial(pick_game, perks),
        EMOTE_RAIN: partial(rain_emotes, perks, twitch),
    }
    support = SupportFeed(twitch)
    feeds: tuple[SupportFeed | ChatBridge, ...] = (support,) if chat is None else (support, chat)
    runs = [support.run(), support.watch_scopes(), PickPrompt(twitch).run()]
    runs += [] if chat is None else [chat.run(), chat.watch_scopes()]
    if OPENROUTER is None:
        logger.info("Ask the AI is off: it needs OpenRouter")
        feed = RedemptionFeed(twitch, tuple(served), feeds)
        return [feed.run(), *runs, *PerkDesk(feed, served).runs()]
    feed = RedemptionFeed(twitch, (ASK_REWARD, *served), feeds)
    desk = QuestionDesk(feed, Answerer(OPENROUTER, store, questions))
    return [feed.run(), desk.run(), *runs, *PerkDesk(feed, served).runs()]


async def _logged_only(text: str) -> None:
    logger.info(f"The owner's channel is off, so only the log says: {text}")


def _owner_told() -> Callable[[str], Awaitable[None]]:
    if OWNER is None:
        logger.info("Notices in the owner's channel are off: set DISCORD_STEWARD_CHANNEL with the Discord bot")
        return _logged_only
    return partial(tell, OWNER, mention=False)


# a dead loop leaves the API up but its feature silent, so the whole process exits and Dokku restarts it
def stop_on_crash(task: asyncio.Task[None]) -> None:
    if task.cancelled() or (error := task.exception()) is None:
        return
    logger.opt(exception=error).error(f"The background task {task.get_name()} crashed, so the backend restarts")
    sentry_sdk.flush()
    os._exit(CRASHED)


def started(run: Coroutine[None, None, None]) -> asyncio.Task[None]:
    task = asyncio.create_task(run, name=run.__qualname__)
    task.add_done_callback(stop_on_crash)
    return task


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        set_up_switch(session)
    observers = _observers()
    runs = [watch(store, observers)] if observers else []
    chat = _chat_bridge()
    runs += _redemption_runs(chat)
    runs += [*_promotion_runs(), ship_regularly(_owner_told())]
    alerts = AlertWatch(ALERTS.rules, Gatherer(ALERTS, store, overlay, TWITCH, utc_now()), bugsink_alerts)
    runs += [watch_alerts(alerts, ALERTS.check_seconds), releases.watch(), watch_seasons(DISCORD, BADGES.guild)]
    runs += _silence_runs()
    runs += (
        [
            watch_badges(DISCORD, BADGES),
            watch_race(DISCORD),
            stay_online(DISCORD.token, chat, presence, DISCORD_OWNER, BADGES.guild),
            measure_recaps(DISCORD.token),
            sweep_regularly(
                DISCORD.token, tidies(DISCORD, TWITCH_CHAT_CHANNEL, None if OWNER is None else OWNER.channel)
            ),
        ]
        if DISCORD
        else []
    )
    runs += [predictions.watch()] if predictions is not None else []
    runs += [prune_regularly(), render_intros_regularly(), forget_regularly(), prune_events_regularly()]
    runs += [measure_articles(ARTICLE_KEYS)] if ARTICLE_KEYS is not None else []
    runs += [recap_daily(store, DISCORD, OPENROUTER)]
    runs += [watch_stalls(StallWatch(store, utc_now()))]
    tasks = [started(run) for run in runs]
    yield
    for task in tasks:
        task.cancel()


app = FastAPI(
    title="RetroSpeedLab API",
    description=(
        "RetroSpeedLab speedruns its own AI-designed 8-bit games with frame-exact movies, verified from power-on. "
        "This API serves the current run, the last run of every RetroSpeedLab24 game, the lab reports and the live "
        "stream."
    ),
    version=APP_VERSION,
    root_path="" if DEVELOPMENT else "/api",
    docs_url="/docs" if DEVELOPMENT else None,
    redoc_url="/redoc" if DEVELOPMENT else None,
    openapi_url="/openapi.json" if DEVELOPMENT else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[WWW_URL, STREAM_URL, GAMES_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
    expose_headers=["ETag", "X-Seeds"],
)
app.middleware("http")(secure_headers)


async def lake_unavailable(request: Request, error: LakeUnavailable) -> Response:
    logger.warning(f'"{request.method} {request.url.path}" waits for the lake: {error}')
    return JSONResponse(
        {"detail": "The lake is unavailable"},
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        headers={"Retry-After": str(SERVED_SECONDS)},
    )


app.exception_handler(LakeUnavailable)(lake_unavailable)


def _client(request: Request) -> str:
    return request.client.host if request.client is not None else UNKNOWN_CLIENT


@app.middleware("http")
async def record_traffic(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    started = perf_counter()
    response = await call_next(request)
    traffic.record(request.method, request.url.path, perf_counter() - started)
    logger.info(f'{_client(request)} "{request.method} {request.url.path}" {response.status_code}')
    return response


app.include_router(reports_router)
app.include_router(lab_runs_router)
app.include_router(chat_router)
if predictions is not None:
    app.include_router(predict_router(predictions))
app.include_router(maintainer_router)
app.include_router(autonomy_router)
app.include_router(tech_stack_router)
app.include_router(live_router)
app.include_router(releases_router(releases))
app.include_router(github_router(bugsink_alerts))
app.include_router(games_router)
app.include_router(highscores_router)
app.include_router(ghosts_router)
app.include_router(ratings_router)
app.include_router(seasons_router)
app.include_router(race_hour_router)
app.include_router(lakehouse_router)
app.include_router(alerts_router)
app.include_router(hosts_router)
app.include_router(engagement_router)
app.include_router(rotation_router)
app.include_router(share_router)
app.include_router(thanks_router)
app.include_router(articles_router(None if SSO is None else Gate(SSO), ARTICLE_KEYS, None if SSO is None else SSO.url))
if KOFI_VERIFICATION_TOKEN is None:
    logger.info("Ko-fi thanks are off: set KOFI_VERIFICATION_TOKEN")
else:
    app.include_router(kofi_router(KOFI_VERIFICATION_TOKEN, DISCORD))
if ORACLE_FEED_KEY is None:
    logger.info("The Oracle on stream is off: set ORACLE_FEED_KEY")
else:
    app.include_router(oracle_router(OracleFeed(SHOWN_ANSWERS), ORACLE_FEED_KEY))
if KUMA_WEBHOOK_TOKEN is None:
    logger.info("Uptime Kuma alerts are off: set KUMA_WEBHOOK_TOKEN")
else:
    app.include_router(kuma_router(KUMA_WEBHOOK_TOKEN, bugsink_alerts))
if DISCORD_LOGIN is None:
    logger.info("Saving highscores is off: set DISCORD_CLIENT_ID and DISCORD_CLIENT_SECRET")
else:
    claims = new_claims()
    app.include_router(sign_in_router(DISCORD_LOGIN, player_sessions(), claims))
    app.include_router(players_router(DISCORD_LOGIN, player_sessions(), claims))
if SSO is None:
    logger.info("The owner sign-in is off: set SSO_URL, SSO_SECRET, DISCORD_OWNER_ID and SSO_HOSTS")
else:
    app.router.routes.insert(0, Host(SSO.host, app=sso_app(SSO, WWW_URL)))
    app.include_router(admin_router(Gate(SSO), Signals(twitch, None if DISCORD is None else presence, overlay)))
for session in (restream, twitch):
    if session is not None:
        app.include_router(oauth_router(session))
if clips is not None:
    app.include_router(clip_router(clips))


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}


if DEVELOPMENT:

    @app.get("/", include_in_schema=False)
    def docs_redirect() -> RedirectResponse:
        return RedirectResponse(url="/docs")


def main() -> None:
    uvicorn.run(
        "retrospeedlab.backend.main:app",
        host="0.0.0.0",
        port=DEVELOPMENT_PORT,
        reload=True,
        reload_dirs=["src"],
        access_log=False,
    )


if __name__ == "__main__":
    main()

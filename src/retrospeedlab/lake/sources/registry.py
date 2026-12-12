from retrospeedlab.lake.settings import Settings
from retrospeedlab.lake.sources.bluesky import bluesky_numbers, bluesky_posts
from retrospeedlab.lake.sources.bugsink import bugsink_numbers
from retrospeedlab.lake.sources.discord import discord_numbers
from retrospeedlab.lake.sources.dropoff import umami_dropoff
from retrospeedlab.lake.sources.github import github_numbers
from retrospeedlab.lake.sources.itch import itch_days, itch_numbers
from retrospeedlab.lake.sources.plays import umami_plays
from retrospeedlab.lake.sources.record import SnapshotSource, Source
from retrospeedlab.lake.sources.rounds import TempoRounds
from retrospeedlab.lake.sources.streamelements import streamelements_numbers
from retrospeedlab.lake.sources.tempo import tempo_days, tempo_lab_costs, tempo_numbers
from retrospeedlab.lake.sources.twitch import twitch_numbers
from retrospeedlab.lake.sources.umami import GAMES_WEBSITE, ITCH_WEBSITE, umami_numbers
from retrospeedlab.lake.sources.uptime import uptime_numbers
from retrospeedlab.lake.sources.variants import umami_variants
from retrospeedlab.lake.sources.youtube import youtube_days, youtube_numbers

NUMBERS = "numbers"
PLAYS = "plays"
DROPOFF = "dropoff"
LAB_COSTS = "lab_costs"
POSTS = "posts"
DAILY = "daily"
VARIANTS = "variants"
HOURLY_TRACE_DAYS = 1
NIGHTLY_TRACE_DAYS = 8


def each_run_sources(settings: Settings) -> list[Source]:
    sources = settings.sources
    return [
        SnapshotSource("uptime", NUMBERS, lambda now: uptime_numbers(sources.uptime)),
        SnapshotSource("twitch", NUMBERS, lambda now: twitch_numbers(sources.twitch, now)),
        SnapshotSource("discord", NUMBERS, lambda now: discord_numbers(sources.discord)),
        SnapshotSource(
            "umami", NUMBERS, lambda now: umami_numbers(sources.umami, settings.engagement.min_exposures, now)
        ),
        SnapshotSource("umami", PLAYS, lambda now: umami_plays(sources.umami, GAMES_WEBSITE, now)),
        SnapshotSource("umami", DROPOFF, lambda now: umami_dropoff(sources.umami, now)),
        SnapshotSource("umami", VARIANTS, lambda now: umami_variants(sources.umami, now)),
        SnapshotSource("itch", NUMBERS, lambda now: itch_numbers(sources.umami, now)),
        SnapshotSource("itch", PLAYS, lambda now: umami_plays(sources.umami, ITCH_WEBSITE, now)),
        SnapshotSource("itch", DAILY, lambda now: itch_days(sources.umami, now)),
        SnapshotSource("tempo", LAB_COSTS, lambda now: tempo_lab_costs(now)),
        TempoRounds(),
        SnapshotSource("bugsink", NUMBERS, lambda now: bugsink_numbers(sources.bugsink)),
        SnapshotSource("bluesky", NUMBERS, lambda now: bluesky_numbers()),
        SnapshotSource("bluesky", POSTS, lambda now: bluesky_posts()),
        SnapshotSource("streamelements", NUMBERS, lambda now: streamelements_numbers(sources.streamelements)),
        SnapshotSource("youtube", NUMBERS, lambda now: youtube_numbers(sources.youtube, now)),
        SnapshotSource("youtube", DAILY, lambda now: youtube_days(sources.youtube, now)),
    ]


def hourly_sources(settings: Settings) -> list[Source]:
    today = SnapshotSource("tempo", DAILY, lambda now: tempo_days(now, HOURLY_TRACE_DAYS))
    return [*each_run_sources(settings), today]


def nightly_sources(settings: Settings) -> list[Source]:
    return [
        *each_run_sources(settings),
        SnapshotSource("tempo", NUMBERS, lambda now: tempo_numbers(now)),
        SnapshotSource("tempo", DAILY, lambda now: tempo_days(now, NIGHTLY_TRACE_DAYS)),
        SnapshotSource("github", NUMBERS, lambda now: github_numbers(settings.sources.github, now)),
    ]

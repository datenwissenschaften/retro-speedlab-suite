# retro-speedlab-suite: implementation plan

One public monorepo for all of RetroSpeedLab, worked by automated developers from the owner's console and Bugsink. This is the only open-task list (it replaces the old `NEXT.md`). Kanso: finished items are removed as soon as they are verified; every open item names its next action; the file is deleted when nothing is open. The implementation plans (`docs/*-implementation-plan.md`) are public with the repository (owner, 2 Dec), since the maintainer's plan runner reads them from `main`; `.dockerignore` keeps them out of the images, and like every doc they hold no internals. The cutover is done (3 Dec): the suite is public and deploys every app; the old repos are archived. Items tagged `(owner)` are the owner's or wait for the owner's go; the maintainer works every other step on its own, one per session. Times are SAST.

## Decisions (owner)
1. **History:** the public repo starts as one squashed commit; nothing of the old histories is imported.
2. **Infrastructure:** public in `deploy/`; hosts, IPs, paths, emails and account IDs come only from configuration that Vaultwarden fills.
3. **Licence:** MIT for code, games and art; copyright "Dr. Franke Datenwissenschaften OÜ"; RetroSpeedLab is the product name and the package author.
4. **Old repos:** archived read-only for 7 days after the cutover, then deleted. Locally they move into `RetroSpeedLab\_bak` once everything is in the suite.
5. **Kanso** is installed globally as the kanso plugin and applies to every agent here.
6. **Dead code** is removed, not moved; vulture and knip gate it.
7. **Unlock keys** are game slugs; every unlock resets once at the cutover.
8. **Games are browser-only** (owner, 1 Dec): no native app, no PortMaster.
9. **Docs** live at docs.retrospeedlab.com with the one tech-stack page and the analytics; the website links them as "For Engineers" in a new window.
10. **Media** (owner, 2 Dec): the music video pipeline and every brand asset live in the suite; its renders, run videos, song, edited sequence and stills are git-ignored for now.

## Owner
1. **Release:** the `release` environment holds `BUTLER_API_KEY`, but the Release run of 3 Dec read it empty. Set it again with `gh secret set BUTLER_API_KEY --env release -R datenwissenschaften/retro-speedlab-suite`, then rerun the last Release run. Remove the Windows, Linux and PortMaster uploads on itch.io.
2. **Old repos:** delete the nine archived `RetroSpeedLab/*` repos 7 days after archiving; remove their deploy keys, old secrets, the old mirrors on Kamado, the autodeploy's old keys and stamps and the dokku git remotes; move the old local folders in `RetroSpeedLab\` into `RetroSpeedLab\_bak`, then delete it; update the memories.
3. **Verify on the servers** (not visible from outside):
   - Maintainer: the plan runner opens its first plan pull request within an hour of an idle maintainer (the console: `resume plans` if paused; the Pause card holds plans too); the AGENTS.md checks pass in its container; an egress allowlist for its container.
   - Runner: `sudo -n -u agent` with the sudoers `env_keep`; Claude runs with `HOME=/home/agent`; the agent cannot read the runner's environment or the deploy key; the lab workspace is `working/.lab/agent/` (mode 1777).
   - Backend: replays of all 24 games with the read guard; the pool (10 + 20 overflow) fits `max_connections`; the database clean-up (`DROP TABLE host_reports`, replaced by `host_metrics`; stale `publishing` YouTube drafts to `failed`).
   - Ops gate: see step 1 of the open-source plan. Backups: the first nightly run logs `restic unlock`.
   - Lake: stream holdouts lose their sample ratio mismatch; the stream writes `gold.stream_quality_*` and the batch `silver.deleted_lab_runs`; the nightly maintenance no longer fails on the stream's tables.
   - Docs: `autodeploy.log` shows the hourly rebuild and `/analytics` names the hour it read the API.
4. **Any time (not blocking):**
   - **YouTube uploads:** Google Cloud console of the YouTube OAuth client → enable YouTube Data API v3 → OAuth consent screen: add scope `https://www.googleapis.com/auth/youtube.upload`, publishing status "In production" → get a refresh token with offline access for both scopes (`youtube.upload`, `yt-analytics.readonly`) as the channel owner → Vaultwarden `YOUTUBE_UPLOAD_REFRESH_TOKEN`; unset `YOUTUBE_REFRESH_TOKEN` on the backend. Watch the first upload: private, scheduled at the slot, category Gaming, not made for kids.
   - **Disk watch:** Uptime Kuma → two Push monitors, "Disk mado" and "Disk kura", heartbeat 900 s; their push URLs into `/var/lib/disk-watch/push-url`, then `deploy/disk/setup.sh`.
   - **Discord bot:** the bot's role gets Read Message History in the announcements channel (recap reactions) and Manage Server (invite attribution); Server settings → enable Community and Onboarding.
   - **Docs analytics (optional):** an Umami website for docs.retrospeedlab.com.
   - **Meta and TikTok:** see `docs/autonomy-implementation-plan.md`.

## Steps

Three servers since 14 Dec (owner): Mado (web), Kura (data) and Kamado (GPU, only the runner, often off). The deploy scripts, labels and docs target them; these steps finish the move.

1. (owner) **Private link to Kamado:** Kura cannot reach Kamado yet, so the runner gets no deploys, secrets or Kafka and Tempo, and Kura's copy of its signal files stays old; the search is paused meanwhile. Next action: Kura joins Mado's WireGuard (`wg0`) as a peer, with Mado forwarding between its peers, and `deploy/wireguard/setup.sh` keeps that in the repository (addresses and keys from Vaultwarden). Then: Kura's SSH config reaches `RUNNER_SERVER` and `RUNNER_DOKKU` over the link; Kafka gets a second listener advertised and published only on Kura's WireGuard address, Tempo's OTLP port is published only there, and the runner's `config.yaml` reads both addresses from required environment settings instead of the Docker names; `verbs.toml` gets `kamado` once its ops gate is reachable. `vaultwarden/setup.sh` then covers Kura's address through the peer check. Never publish Kafka or Tempo on a public address.
2. **Equivalence classes in the tests:** the suite holds about 2,260 test functions and 220 Gherkin scenarios, far past Kanso's 100, so tests that cover the same class of input merge into one parameterized test before more tests join. Baseline of `tests/games` (25 Dec): 1,015 test functions, 1,324 collected tests, 834 s. Done: `the_wrapper_reads_the_console_ram` and `one_action_presses_start` live once in `tests/games/test_speedrun.py`, parameterized over every slug in `collection.yaml`: 981 functions, 1,336 collected tests (all 24 games now, not 21 and 15), 734 s. Done: `any_memory_reads_without_crashing` lives once in `tests/games/test_speedrun.py`, over the 12 games whose speedrun test module holds a `NOISE_FIELDS` table (address and values), and now also tries all-zero memory in every one of them: 970 functions, 1,336 collected tests, 766 s (run-to-run noise; the merged test takes under a second). Done: the savestate check (save the RAM halfway through the game's `full.route`, play the rest from the copy and from the original, compare) lives once in `tests/games/test_speedrun.py` as `a_savestate_resumes_the_same_run`, over all 24 games; it replaces 10 copies in 10 games (cinderhook, counterfall, deepset, hushbeat, sluicewell, and under other names in blinkwisp, comet_courier, drumfort, sumspire, zenith_rush): 961 functions, 1,350 collected tests, 754 s. Done: the console contract (the engine loads the cartridge with the title and version `collection.yaml` lists, and power-on shows the title screen) lives once in `tests/games/test_collection.py` as `the_cartridge_follows_the_console_contract`, over all 24 games; the loader already enforces the semantic version and `RAM_SIZE`. It replaces 49 copies: `the_cartridge_follows_the_console_contract` (5), `the_engine_loads_the_cartridge` (22, with zenith_rush's `engine_loads_the_cartridge`) and `reset_shows_the_title_screen` (22, with zenith_rush's `reset_shows_the_title`): 912 functions, 1,301 collected tests, 701 s (run-to-run noise is about ±30 s). Names that still recur across games in `tests/games`: `every_sprite_sits_inside_its_image_bank` (21), `select_on_the_unlocked_title_starts_endless` and `select_on_the_locked_title_changes_nothing` (19 each), `play_sound_handles_every_frame_of_the_run` (16), `the_same_seed_and_inputs_replay_the_same_run` and `every_moment_of_the_run_draws_a_busy_screen` (15 each), `the_full_route_wins_on_the_same_frame_when_unlocked` (14). Next action: merge `every_sprite_sits_inside_its_image_bank` into one parameterized test over every game the same way (some games name it `every_sprite_has_a_frame`), and record the count and the run time after. Experiment: none, players never see the tests.

## Later, after phase 2

Parked while RetroSpeedLab is in phase 2, traffic (see the growth plan): move these steps back under `## Steps` after it.
1. **Typed backend:** pyright excludes `src/retrospeedlab/backend` (303 errors) and `tests/backend` (~576). Next action: TypedDicts or models for the Twitch payloads in `twitch/support.py` and `twitch/redemptions.py`; narrow the exclude to the folders still untyped, one package per session, until it goes.
2. **Runner config out of the game folder:** the agent can rename files in the group-writable game folder, `config.yaml` included. Next action: the runner reads its game config from outside the game folder (`deploy/runner/`); touches `deploy/`, so the owner merges it.
3. **Contracts:** backend, runner, lake and search share msgspec types for HTTP and Kafka (incl. the allocation shares). Next action: one msgspec module per Kafka topic, owned by the producer's feature, used by producer and consumer, starting with the allocation shares; then `web/shared` gets its types from the backend's OpenAPI schema.
4. **Shared clients:** GitHub and Discord stay split by caller. Next action: compare the callers of each and merge them into one sync client per service only where the calls overlap; record the decision here if they stay split.

## Open
- **Unused game constants** (audit #1 finding 16): removed with each game's next real change, so a game is not touched for them alone.

## Risks
- **One lock** over CUDA torch, Airflow, PySpark, pyxel and FastAPI: Airflow 3.4.1 needs FastAPI 0.142 or newer.
- **Public infrastructure scripts:** hosts and paths come only from config; the ops gate's security rests on backend-signed approvals, not on hiding them.
- **Big bang:** avoided; the old repos keep deploying until the cutover.

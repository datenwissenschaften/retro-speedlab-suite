import fcntl
import os
import shutil
import subprocess
import threading
import time
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from repo_steward.loop import POLLED
from repo_steward.maintain import LOCK_FILE

AUTODEPLOY = Path(__file__).parents[2] / "deploy" / "autodeploy" / "autodeploy.sh"
REPORT = AUTODEPLOY.with_name("report.sh")
MIRROR = "retro-speedlab-suite.git"
GOOD = "a" * 40
BAD = "b" * 40
NEWER = "c" * 40
SESSION_SECONDS = 1.0
RUNNER = "retro-speedlab-runner"
BACKEND = "retro-speedlab-backend"
WWW = "retro-speedlab-frontend"
STREAM = "retro-speedlab-stream"
DOCS = "retro-speedlab-docs"
SITE = "retro-speedlab-games"
LAKEHOUSE = "retro-speedlab-lakehouse"
MAINTAINER = "retro-speedlab-maintainer"
ASK = "retro-speedlab-ask"
MAIN_APPS = [BACKEND, WWW, STREAM, DOCS, SITE, ASK]
PYTHON_APPS = {RUNNER, BACKEND, DOCS, SITE, LAKEHOUSE, MAINTAINER, ASK}
scenarios("features/autodeploy_rollback.feature")
PASSING_CI = """
read_token() { echo read-token; }
ci_passed() { [[ "$1" == read-token ]]; }
sleep() { :; }
"""


def without_git(environment: Mapping[str, str]) -> dict[str, str]:
    return {name: value for name, value in environment.items() if not name.startswith("GIT_")}


@dataclass(slots=True, frozen=True)
class Host:
    home: Path
    workspace: Path
    working: Path
    signals: Path
    temporary: Path

    def stamp(self, app: str, kind: str) -> Path:
        return self.home / f".{app}.{kind}"

    def calls(self) -> list[str]:
        path = self.home / "calls"
        return path.read_text(encoding="utf-8").splitlines() if path.is_file() else []

    def run(self, body: str, environment: dict[str, str]) -> str:
        paths = {"CALLS": str(self.home / "calls"), "TMPDIR": str(self.temporary)}
        variables = without_git(os.environ) | paths | environment
        script = f'source "{self.home / AUTODEPLOY.name}"\n{body}'
        return subprocess.run(["bash", "-c", script], env=variables, capture_output=True, text=True, check=True).stdout


@pytest.fixture
def host(tmp_path: Path) -> Host:
    home = tmp_path / "speedlab" / "autodeploy"
    workspace = tmp_path / "speedlab" / "maintainer"
    working = tmp_path / "working"
    signals = tmp_path / "signals"
    temporary = tmp_path / "tmp"
    for folder in (home, workspace, working, signals, temporary):
        folder.mkdir(parents=True)
    (workspace / LOCK_FILE).touch()
    script = AUTODEPLOY.read_text(encoding="utf-8")
    script = script.replace("{{RUNNER_SIGNALS_DIR}}", str(signals))
    (home / AUTODEPLOY.name).write_text(script, encoding="utf-8")
    shutil.copy(REPORT, home / REPORT.name)
    return Host(home, workspace, working, signals, temporary)


def git(repository: Path, *arguments: str) -> str:
    command = ["git", "-C", str(repository), "-c", "user.name=test", "-c", "user.email=test@example.com", *arguments]
    found = subprocess.run(command, env=without_git(os.environ), capture_output=True, text=True, check=True)
    return found.stdout.strip()


def commit(repository: Path, path: str) -> str:
    (repository / path).parent.mkdir(parents=True, exist_ok=True)
    (repository / path).write_text(path, encoding="utf-8")
    git(repository, "add", "--all")
    git(repository, "commit", "--quiet", "--message", path)
    return git(repository, "rev-parse", "HEAD")


@pytest.fixture
def mirror(host: Host) -> Path:
    repository = host.home / MIRROR
    repository.mkdir()
    git(repository, "init", "--quiet", "--initial-branch=main")
    return repository


def changed_apps(host: Host, deployed: str, wanted: str) -> set[str]:
    body = 'for app in "${!FOLDERS[@]}"; do changed "${app}" "${DEPLOYED}" "${WANTED}" && echo "${app}" || true; done'
    return set(host.run(body, {"DEPLOYED": deployed, "WANTED": wanted}).split())


@pytest.mark.parametrize(
    ("path", "apps"),
    [
        ("web/site/App.vue", {WWW}),
        ("web/stream/main.js", {STREAM}),
        ("web/shared/api.js", {WWW, STREAM, ASK}),
        ("web/package-lock.json", {WWW, STREAM, ASK}),
        ("web/pressKit.js", {WWW, STREAM, ASK}),
        ("web/branding/brand-kit/banner.png", {WWW}),
        ("web/ask/OracleCabinet.vue", {ASK, STREAM}),
        ("src/retrospeedlab/ask/app.py", {ASK}),
        ("docs-site/pages/deploy.md", {DOCS, LAKEHOUSE}),
        ("docs-site/mkdocs.yml", {DOCS}),
        ("src/retrospeedlab/docs_site/macros.py", {DOCS}),
        ("src/retrospeedlab/games/collection.yaml", {RUNNER, BACKEND, DOCS, SITE, LAKEHOUSE, WWW, STREAM}),
        ("deploy/www/www.conf", {WWW}),
        ("web/gamePages.js", {WWW, STREAM}),
        ("src/retrospeedlab/retry.py", PYTHON_APPS),
        ("uv.lock", PYTHON_APPS),
        ("src/retrospeedlab/games/comet_courier/game.py", {RUNNER, BACKEND, SITE, LAKEHOUSE}),
        ("src/retrospeedlab/engine/console.py", {RUNNER, BACKEND, DOCS, SITE, LAKEHOUSE}),
        ("src/retrospeedlab/search/beam.py", {RUNNER, LAKEHOUSE}),
        ("src/retrospeedlab/arcade/site.py", {SITE}),
        ("src/retrospeedlab/articles/board.py", {MAINTAINER}),
        ("src/retrospeedlab/backend/discord/owner.py", {BACKEND, MAINTAINER}),
        ("deploy/backend/Dockerfile", {BACKEND}),
        ("deploy/lake/dags/hourly.py", {LAKEHOUSE}),
        ("tests/search/test_beam.py", set[str]()),
        ("docs/plan.md", set[str]()),
    ],
)
def test_an_app_deploys_only_when_its_folders_changed(host: Host, mirror: Path, path: str, apps: set[str]) -> None:
    deployed = commit(mirror, "README.md")
    assert changed_apps(host, deployed, commit(mirror, path)) == apps


@pytest.mark.parametrize("deployed", ["", "0" * 40])
def test_an_app_without_a_known_deployed_commit_deploys(host: Host, mirror: Path, deployed: str) -> None:
    assert changed_apps(host, deployed, commit(mirror, "README.md")) == {RUNNER, *MAIN_APPS, LAKEHOUSE, MAINTAINER}


@pytest.mark.parametrize(
    ("runs", "passed"),
    [
        ('[{"name": "CI", "conclusion": "success"}]', True),
        ('[{"name": "CI", "conclusion": "failure"}]', False),
        ('[{"name": "CI", "conclusion": null}]', False),
        ('[{"name": "Release", "conclusion": "success"}]', False),
        ("[]", False),
    ],
)
def test_a_suite_commit_passed_ci_only_when_its_ci_run_succeeded(host: Host, runs: str, passed: bool) -> None:
    fake = f"github() {{ [[ $1 == read-token ]] && echo '{{\"workflow_runs\": {runs}}}'; }}"
    said = host.run(f"{fake}\nci_passed read-token {GOOD} && echo passed || echo waiting", {})
    assert said.strip() == ("passed" if passed else "waiting")


@pytest.mark.parametrize(("runs", "newest"), [(f'[{{"head_sha": "{GOOD}"}}]', GOOD), ("[]", "")])
def test_the_newest_passed_commit_is_main_s_latest_green_ci_run(host: Host, runs: str, newest: str) -> None:
    fake = f"github() {{ [[ $1 == read-token ]] && echo '{{\"workflow_runs\": {runs}}}'; }}"
    assert host.run(f"{fake}\nnewest_passed read-token", {}).strip() == newest


SUITE_FAKES = """
git() {
    case " $* " in
    *" fetch "*) [[ "${FETCH}" == ok ]] || { echo "${FETCH}" >&2; return 128; } ;;
    *" rev-parse "*) echo "${MAIN}" ;;
    *" merge-base "*) ;;
    *" diff "*) [[ "$5" == "$6" ]] ;;
    *" push "*) echo "push ${*: -2:1}" >>"${CALLS}"; [[ "${*: -2:1}" != *":${FAILING}" ]] ;;
    esac
}
newest_passed() { echo "${PASSED}"; }
ci_passed() { echo "ci $2" >>"${CALLS}"; [[ -n "${PASSED}" && "$2" == "${PASSED}" ]]; }
mirror_signals() { [[ "${KAMADO}" == on ]]; }
refresh_wheelhouse() { echo "wheelhouse $1" >>"${CALLS}"; [[ "${WHEELS}" == ok ]]; }
deploy_runner() { echo "runner $1" >>"${CALLS}"; }
deploy_lakehouse() { echo "lakehouse $1" >>"${CALLS}"; }
deploy_maintainer() { echo "maintainer $1" >>"${CALLS}"; }
ssh() { echo '[{"Name": "/web.1", "State": {"Running": true}, "RestartCount": 0}]'; }
curl() { :; }
"""
PUSHES = [f"push {{{{DOKKU}}}}:{app}" for app in MAIN_APPS]
DENIED = "git@github.com: Permission denied (publickey)."


def deploy_suite(host: Host, fetch: str, main: str, passed: str, failing: str, kamado: str, wheels: str) -> str:
    environment = {
        "MAIN": main,
        "PASSED": passed,
        "FETCH": fetch,
        "FAILING": failing,
        "KAMADO": kamado,
        "WHEELS": wheels,
    }
    return host.run(f"{PASSING_CI}{SUITE_FAKES}\ndeploy_suite", environment)


def test_every_app_deploys_main_one_at_a_time_after_its_ci_run_passed(host: Host) -> None:
    said = deploy_suite(host, "ok", GOOD, GOOD, "none", "on", "ok")
    assert host.calls() == [
        f"wheelhouse {GOOD}",
        f"runner {GOOD}",
        f"ci {GOOD}",
        *PUSHES,
        f"lakehouse {GOOD}",
        f"maintainer {GOOD}",
    ]
    assert all(f"{app}: {GOOD[:7]} deployed" in said for app in MAIN_APPS)
    assert all(host.stamp(app, "deployed").read_text(encoding="utf-8").strip() == GOOD for app in MAIN_APPS)


# waiting for main itself never ended while merges came faster than CI ran (24 Dec)
def test_a_newer_main_still_in_ci_deploys_the_newest_commit_whose_ci_passed(host: Host) -> None:
    deploy_suite(host, "ok", NEWER, GOOD, "none", "off", "ok")
    assert host.calls() == [f"wheelhouse {GOOD}", f"ci {GOOD}", *PUSHES, f"lakehouse {GOOD}", f"maintainer {GOOD}"]
    assert all(host.stamp(app, "deployed").read_text(encoding="utf-8").strip() == GOOD for app in MAIN_APPS)


def test_a_switched_off_kamado_skips_the_runner_quietly_and_the_other_apps_deploy(host: Host) -> None:
    said = deploy_suite(host, "ok", GOOD, GOOD, "none", "off", "ok")
    assert host.calls() == [f"wheelhouse {GOOD}", f"ci {GOOD}", *PUSHES, f"lakehouse {GOOD}", f"maintainer {GOOD}"]
    assert RUNNER not in said


def test_a_wheelhouse_that_could_not_be_filled_holds_the_runner_and_the_other_apps_deploy(host: Host) -> None:
    deploy_suite(host, "ok", GOOD, GOOD, "none", "on", "failing")
    assert host.calls() == [f"wheelhouse {GOOD}", f"ci {GOOD}", *PUSHES, f"lakehouse {GOOD}", f"maintainer {GOOD}"]


SIGNAL_FILES = {
    "comet_courier/.lab-run",
    "comet_courier/hints.json",
    "comet_courier/knowledge.yaml",
    "comet_courier/cache/tas/record.msgpack",
    "comet_courier/cache/tas/search.log",
    "comet_courier/cache/tas/stuck.json",
    "comet_courier/cache/tas/journal.json",
    "comet_courier/cache/tas/levels.msgpack",
    "comet_courier/cache/tas/progress.msgpack",
    "comet_courier/agent/reports/2026-12-14.md",
    "comet_courier/lab/2026-12-14T1000.jsonl",
}
BULKY_FILES = {
    "comet_courier/cache/tas/run.mp4",
    "comet_courier/cache/tas/archives/0001/record.msgpack",
    "comet_courier/retired/pre-2.0.0/hints.json",
    "comet_courier/agent/workspace/notes.md",
    "reports/summary.md",
}
# Kamado's Dokku runs the command in the runner's container, whose working directory holds the working folder
LOCAL_DOKKU = """
ssh() {
    shift 4
    case "$2" in
    ps:report) echo "${RUNNING}" ;;
    enter) echo "enter $3 $4" >>"${CALLS}"; shift 4; (cd "${CONTAINER}" && "$@") ;;
    run) echo "run $3" >>"${CALLS}"; shift 3; (cd "${CONTAINER}" && "$@") ;;
    esac || return
    return "${STATUS}"
}
"""
NEEDS_RSYNC = pytest.mark.skipif(shutil.which("rsync") is None, reason="mirror_signals needs rsync")


def mirrored(host: Host, running: str, status: int) -> set[str]:
    environment = {"RUNNING": running, "CONTAINER": str(host.working.parent), "STATUS": str(status)}
    host.run(f"{LOCAL_DOKKU}\nmirror_signals || true", environment)
    return {path.relative_to(host.signals).as_posix() for path in host.signals.rglob("*") if path.is_file()}


@NEEDS_RSYNC
def test_kura_mirrors_only_the_runner_s_signal_files_and_drops_what_the_runner_removed(host: Host) -> None:
    for path in SIGNAL_FILES | BULKY_FILES:
        (host.working / path).parent.mkdir(parents=True, exist_ok=True)
        (host.working / path).write_text(path, encoding="utf-8")
    assert mirrored(host, "true", 0) == SIGNAL_FILES
    (host.working / "comet_courier" / ".lab-run").unlink()
    assert mirrored(host, "true", 0) == SIGNAL_FILES - {"comet_courier/.lab-run"}
    assert host.calls() == [f"enter {RUNNER} web"] * 2


@NEEDS_RSYNC
def test_a_stopped_runner_s_signal_files_come_through_a_one_off_container(host: Host) -> None:
    (host.working / "comet_courier").mkdir()
    (host.working / "comet_courier" / "hints.json").write_text("[]", encoding="utf-8")
    assert mirrored(host, "false", 0) == {"comet_courier/hints.json"}
    assert host.calls() == [f"run {RUNNER}"]


@NEEDS_RSYNC
def test_a_runner_without_signal_files_leaves_none_on_kura(host: Host) -> None:
    (host.signals / "comet_courier").mkdir()
    (host.signals / "comet_courier" / "hints.json").write_text("[]", encoding="utf-8")
    assert mirrored(host, "true", 0) == set()


@NEEDS_RSYNC
def test_a_search_log_that_grows_while_tar_reads_it_still_mirrors(host: Host) -> None:
    (host.working / "comet_courier" / "cache" / "tas").mkdir(parents=True)
    (host.working / "comet_courier" / "cache" / "tas" / "search.log").write_text("turn", encoding="utf-8")
    assert mirrored(host, "true", 1) == {"comet_courier/cache/tas/search.log"}


@NEEDS_RSYNC
@pytest.mark.parametrize(("status", "files"), [(255, {"comet_courier/hints.json"}), (1, set[str]())])
def test_a_failed_read_keeps_kura_s_copy(host: Host, status: int, files: set[str]) -> None:
    (host.signals / "comet_courier").mkdir()
    (host.signals / "comet_courier" / "knowledge.yaml").write_text("old", encoding="utf-8")
    for path in files:
        (host.working / path).parent.mkdir(parents=True, exist_ok=True)
        (host.working / path).write_text("new", encoding="utf-8")
    assert mirrored(host, "true", status) == {"comet_courier/knowledge.yaml"}


def test_without_any_passed_ci_run_on_main_nothing_deploys(host: Host) -> None:
    said = deploy_suite(host, "ok", GOOD, "", "none", "on", "ok")
    assert host.calls() == []
    assert "retro-speedlab-suite: no commit on main has a passed CI run yet" in said


def test_a_failed_push_is_retried_at_the_next_poll_and_the_others_are_not_pushed_again(host: Host) -> None:
    said = deploy_suite(host, "ok", GOOD, GOOD, STREAM, "on", "ok")
    assert f"{STREAM}: deploy of {GOOD[:7]} failed, see {STREAM}.deploy.log" in said
    assert not host.stamp(STREAM, "deployed").exists()
    (host.home / "calls").unlink()
    deploy_suite(host, "ok", GOOD, GOOD, "none", "on", "ok")
    assert [call for call in host.calls() if call.startswith("push")] == [f"push {{{{DOKKU}}}}:{STREAM}"]


def test_a_failed_fetch_skips_every_suite_app_and_says_why(host: Host) -> None:
    said = deploy_suite(host, DENIED, GOOD, GOOD, "none", "on", "ok")
    assert f"retro-speedlab-suite: fetch 3 of 3 from GitHub failed: {DENIED}" in said
    assert "retro-speedlab-suite: skipped until the next run" in said
    assert host.calls() == []


FILL_FAKES = """
bash() { echo "fill ${1#"${TMPDIR}"/*/} ${WHEELHOUSE_DIR}" >>"${CALLS}"; [[ "${FILL}" == ok ]]; }
"""
FILLED = "fill deploy/wheelhouse.sh {{WHEELHOUSE_DIR}}"
WHEELHOUSE_INPUTS = [
    "uv.lock",
    "deploy/lake/jars.lock",
    "deploy/lake/java.lock",
    "deploy/runner/Dockerfile",
    "deploy/wheelhouse.sh",
]


def pin(mirror: Path, pins: str) -> str:
    (mirror / "uv.lock").write_text(pins, encoding="utf-8")
    git(mirror, "commit", "--quiet", "--all", "--message", pins)
    return git(mirror, "rev-parse", "HEAD")


def refresh_wheelhouse(host: Host, wanted: str, fill: str) -> str:
    return host.run(f"{FILL_FAKES}\nrefresh_wheelhouse {wanted} || echo held", {"FILL": fill})


def test_the_wheelhouse_fills_once_for_each_set_of_pins_and_not_for_other_commits(host: Host, mirror: Path) -> None:
    for path in WHEELHOUSE_INPUTS:
        commit(mirror, path)
    first = pin(mirror, "pyyaml==6.0.3")
    assert f"wheelhouse: filled for {first[:7]}" in refresh_wheelhouse(host, first, "ok")
    assert refresh_wheelhouse(host, commit(mirror, "README.md"), "ok") == ""
    moved = pin(mirror, "pyyaml==6.0.5")
    refresh_wheelhouse(host, moved, "ok")
    assert host.calls() == [FILLED, FILLED]


def test_a_failed_fill_holds_the_runner_says_so_and_is_tried_again_at_the_next_run(host: Host, mirror: Path) -> None:
    for path in WHEELHOUSE_INPUTS:
        commit(mirror, path)
    wanted = pin(mirror, "pyyaml==6.0.5")
    said = refresh_wheelhouse(host, wanted, "failing")
    assert f"wheelhouse: filling for {wanted[:7]} failed, see wheelhouse.log; the runner waits" in said
    assert said.strip().endswith("held")
    assert "filled" in refresh_wheelhouse(host, wanted, "ok")
    assert host.calls() == [FILLED, FILLED]


RUNNER_FAKES = """
git() {
    case " $* " in
    *" diff "*) [[ "$5" == "$6" ]] ;;
    *" show "*) printf 'collection: ../games\\nturn_minutes: 120\\n' ;;
    esac
}
bash() { echo "deploy ${1#"${TMPDIR}"/*/} wheelhouse ${WHEELHOUSE_DIR}" >>"${CALLS}"; [[ "${DEPLOY}" == ok ]]; }
date() { echo "${NOW}"; }
ssh() { [[ "$*" == *" ps:report retro-speedlab-runner --running" ]] && echo "${RUNNING:-true}"; }
"""
TURN_BOUNDARY = 1795557600
TURN_ENDS = str(TURN_BOUNDARY - 10 * 60)
MID_TURN = str(TURN_BOUNDARY - 90 * 60)
RUNNER_DEPLOYED = "deploy deploy/runner/deploy.sh wheelhouse {{WHEELHOUSE_DIR}}"


def deploy_runner(host: Host, now: str, deploy: str, running: str) -> str:
    environment = {"NOW": now, "DEPLOY": deploy, "RUNNING": running}
    return host.run(f"{PASSING_CI}{RUNNER_FAKES}\ndeploy_runner {GOOD}", environment)


@pytest.mark.parametrize(
    ("minutes_before_the_boundary", "ends_soon"), [(120, False), (31, False), (30, True), (1, True)]
)
def test_the_runner_deploys_only_in_the_last_half_hour_of_a_search_turn(
    host: Host, minutes_before_the_boundary: int, ends_soon: bool
) -> None:
    now = str(TURN_BOUNDARY - minutes_before_the_boundary * 60)
    said = host.run(f"{RUNNER_FAKES}\nturn_ends_soon && echo soon || echo later", {"NOW": now})
    assert said.strip() == ("soon" if ends_soon else "later")


def test_the_runner_deploys_a_commit_with_a_passed_ci_run_at_the_end_of_a_search_turn(host: Host) -> None:
    said = deploy_runner(host, TURN_ENDS, "ok", "true")
    assert f"{RUNNER}: {GOOD[:7]} deployed" in said
    assert host.calls() == [RUNNER_DEPLOYED]
    assert host.stamp(RUNNER, "deployed").read_text(encoding="utf-8").strip() == GOOD


def test_the_runner_holds_a_commit_until_the_search_turn_ends(host: Host) -> None:
    said = deploy_runner(host, MID_TURN, "ok", "true")
    assert "holding the deploy for the last 30 minutes of the search turn" in said
    assert host.calls() == []


def test_a_lab_session_holds_the_runner_deploy(host: Host) -> None:
    (host.signals / "comet_courier").mkdir()
    (host.signals / "comet_courier" / ".lab-run").touch()
    assert deploy_runner(host, TURN_ENDS, "ok", "true") == ""
    assert host.calls() == []


def test_a_failed_runner_deploy_waits_three_hours_for_the_next_attempt(host: Host) -> None:
    said = deploy_runner(host, TURN_ENDS, "failing", "true")
    assert f"{RUNNER}: deploy of {GOOD[:7]} failed" in said
    assert not host.stamp(RUNNER, "deployed").exists()
    assert deploy_runner(host, TURN_ENDS, "ok", "true") == ""
    assert host.calls() == [RUNNER_DEPLOYED]


def test_a_stopped_runner_is_deployed_again_mid_turn_without_new_commits(host: Host) -> None:
    host.stamp(RUNNER, "deployed").write_text(GOOD + "\n", encoding="utf-8")
    said = deploy_runner(host, MID_TURN, "ok", "false")
    assert f"{RUNNER}: not running, deploying {GOOD[:7]} now" in said
    assert host.calls() == [RUNNER_DEPLOYED]


HEALTH_FAKES = """
git() {
    case " $* " in
    *" diff "*) [[ "$5" == "$6" || "$5..$6" == "${UNCHANGED}" ]] ;;
    *" push "*) local ref="${*: -1}"; echo "deploy ${ref%%:*}" >>"${CALLS}" ;;
    *" checkout "*) echo "deploy ${*: -1}" >>"${CALLS}" ;;
    esac
}
bash() { :; }
sudo() { case "$3" in top) echo "PID COMMAND" ;; logs) echo "${LOGS}" ;; esac; }
ssh() { [[ "$*" != *" ps:inspect "* ]] || echo "${CONTAINERS}"; }
shipped() { tail -n 1 "${CALLS}" 2>/dev/null; }
curl() { [[ "${SILENT}" == never || ("${SILENT}" == after && "$(shipped)" != "deploy ${BAD}") ]]; }
report_ops() { echo "report $1 $2" >>"${CALLS}"; echo "$4" >"${CALLS}.cause"; }
"""
UNANSWERED = "A poll was not answered: HTTPStatusError(\"Client error '404 Not Found' for url '.../pulls/18'\")"
DEPLOYS = {
    **{app: f"deploy_app {app}" for app in MAIN_APPS},
    LAKEHOUSE: "deploy_lakehouse",
    MAINTAINER: "deploy_maintainer",
}


def containers(running: str, restarts: int) -> str:
    return f'[{{"Name": "/web.1", "State": {{"Running": {running}}}, "RestartCount": {restarts}}}]'


HEALTHY = {"CONTAINERS": containers("true", 0), "LOGS": POLLED, "SILENT": "never"}
HEALTH = {
    "healthy": HEALTHY,
    "stopped": HEALTHY | {"CONTAINERS": containers("false", 0)},
    "restarting": HEALTHY | {"CONTAINERS": containers("true", 2)},
    "silent": HEALTHY | {"SILENT": "after"},
    "unpolled": HEALTHY | {"LOGS": f"WARNING | {UNANSWERED}"},
}


def ship(host: Host, app: str, wanted: str, health: Mapping[str, str], unchanged: str) -> str:
    environment = {**health, "BAD": BAD, "UNCHANGED": unchanged}
    return host.run(f"{PASSING_CI}{HEALTH_FAKES}\n{DEPLOYS[app]} {wanted}", environment)


@given(parsers.parse("{app} runs the last good commit"), target_fixture="app")
def runs_the_last_good_commit(host: Host, app: str) -> str:
    host.stamp(app, "deployed").write_text(GOOD, encoding="utf-8")
    return app


@when(parsers.parse("the autodeploy ships a commit that leaves it {worse}"))
def ships_a_commit(host: Host, app: str, worse: str) -> None:
    ship(host, app, BAD, HEALTH[worse], "")


@when("the autodeploy ships a commit while the app's health URL is already silent")
def ships_while_silent(host: Host, app: str) -> None:
    ship(host, app, BAD, HEALTHY | {"SILENT": "always"}, "")


@then("the app runs the last good commit again")
def runs_the_good_commit_again(host: Host, app: str) -> None:
    assert host.calls()[:2] == [f"deploy {BAD}", f"deploy {GOOD}"]
    assert host.stamp(app, "deployed").read_text(encoding="utf-8") == GOOD


@then(parsers.parse("a rollback alert names {app}, both commits and that {why}"))
def a_rollback_alert(host: Host, app: str, why: str) -> None:
    assert host.calls()[2:] == [f"report deploy_rollback {app}"]
    cause = (host.home / "calls.cause").read_text(encoding="utf-8")
    assert all(said in cause for said in (BAD, GOOD, why))


@then("the refused commit is not deployed again until the app's folders change")
def refused_until_changed(host: Host, app: str) -> None:
    ship(host, app, BAD, HEALTHY, "")
    ship(host, app, NEWER, HEALTHY, f"{BAD}..{NEWER}")
    assert len(host.calls()) == 3
    ship(host, app, NEWER, HEALTHY, "")
    assert host.calls()[3:] == [f"deploy {NEWER}"]


@then("the new commit is stamped as deployed and nothing is reported")
def stamped(host: Host, app: str) -> None:
    assert host.calls() == [f"deploy {BAD}"]
    assert host.stamp(app, "deployed").read_text(encoding="utf-8").strip() == BAD


def test_the_maintainer_deploy_waits_for_the_running_session_and_then_ships(host: Host) -> None:
    lock = (host.workspace / LOCK_FILE).open("w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    session_ends = threading.Timer(SESSION_SECONDS, lock.close)
    session_ends.start()
    started = time.monotonic()
    ship(host, MAINTAINER, BAD, HEALTHY, "")
    session_ends.join()
    assert time.monotonic() - started >= SESSION_SECONDS
    assert host.calls() == [f"deploy {BAD}"]


def test_the_rollback_alert_names_the_last_unanswered_poll_of_the_refused_deploy(host: Host) -> None:
    ship(host, MAINTAINER, BAD, HEALTH["unpolled"], "")
    cause = (host.home / "calls.cause").read_text(encoding="utf-8")
    assert f"Last unanswered poll: {UNANSWERED}." in cause


def test_the_ops_store_url_comes_from_the_dsn(host: Host) -> None:
    said = host.run('store_url "https://key@bugs.example.com/12"', {})
    assert said.strip() == "https://bugs.example.com/api/12/store/"


LAKEHOUSE_FAKES = """
git() { case " $* " in *" diff "*) [[ "$5" == "$6" ]] ;; esac; }
sudo() {
    case "$3" in
    top) [[ "${WORKER}" != "${UNREADABLE}" ]] || return 1
        printf 'PID COMMAND\\n1 airflow scheduler\\n2 airflow worker -- LocalExecutor: %s\\n' "${WORKER}" ;;
    exec) echo "$7 $8" >>"${CALLS}"; [[ "$7" != "${FAILING}" ]] ;;
    esac
}
bash() { echo "deploy ${1#"${TMPDIR}"/*/} ${*:2}" >>"${CALLS}"; }
ssh() { echo '[{"Name": "/airflow.1", "State": {"Running": true}, "RestartCount": 0}]'; }
"""
PAUSES = [f"pause {dag}" for dag in ("lakehouse_hourly", "lakehouse_nightly", "lakehouse_mining")]
UNPAUSES = [f"un{pause}" for pause in PAUSES]
IDLE = "<idle>"
UNREADABLE = "unreadable"


def deploy_lakehouse(host: Host, worker: str, failing: str) -> str:
    environment = {"WORKER": worker, "UNREADABLE": UNREADABLE, "FAILING": failing}
    return host.run(f"{PASSING_CI}{LAKEHOUSE_FAKES}\ndeploy_lakehouse {GOOD}", environment)


def test_a_running_airflow_task_holds_the_lakehouse_deploy_with_the_dags_paused(host: Host) -> None:
    said = deploy_lakehouse(host, "01a20fa5-e7ae-71a5-b1e2-53f9a20934f7", "none")
    assert "once the running task ends" in said
    assert host.calls() == PAUSES


# a second check after the passed CI run let every new merge in between restart the wait, so the lake never shipped
def test_an_idle_airflow_deploys_the_lakehouse_between_pausing_and_unpausing_the_dags(host: Host) -> None:
    said = deploy_lakehouse(host, IDLE, "none")
    assert f"{GOOD[:7]} deployed" in said
    assert host.calls() == [*PAUSES, f"deploy deploy/lake/dokku/deploy.sh {LAKEHOUSE}", *UNPAUSES]
    assert host.stamp(LAKEHOUSE, "deployed").read_text(encoding="utf-8").strip() == GOOD


def test_unreadable_airflow_processes_hold_the_lakehouse_deploy_with_the_dags_running(host: Host) -> None:
    said = deploy_lakehouse(host, UNREADABLE, "none")
    assert "Airflow's processes could not be read" in said
    assert host.calls() == [*PAUSES, *UNPAUSES]


def test_a_dag_that_cannot_be_paused_holds_the_lakehouse_deploy(host: Host) -> None:
    said = deploy_lakehouse(host, IDLE, "pause")
    assert "airflow dags pause lakehouse_hourly failed" in said
    assert host.calls() == [*PAUSES, *UNPAUSES]


COVERAGE_FAKES = """
ssh() { [[ -n "${TOKEN}" ]] && echo "${TOKEN}"; }
github() {
    [[ "$1" == "${TOKEN}" ]] || return 22
    case "$2" in
    *"/workflows/ci.yml/runs"*) echo "{\\"workflow_runs\\": ${RUNS}}" ;;
    *"/artifacts?name=coverage-site") echo "{\\"artifacts\\": ${ARTIFACTS}}" ;;
    *"/artifacts/7/zip") cp "${ZIP}" "$4" ;;
    esac
}
git() {
    case " $* " in
    *" push "*) echo "push ${*: -2} $(command git -C "$2" ls-files | xargs)" >>"${CALLS}"; [[ "${PUSH}" == ok ]] ;;
    *) command git "$@" ;;
    esac
}
"""
GREEN_RUN = '[{"id": 41}]'
COVERAGE_SITE = '[{"id": 7, "expired": false}]'
SITE_FILES = "Dockerfile coverage.conf site/badges/tests.svg site/index.html"
PUSHED = f"push {{{{DOKKU}}}}:retro-speedlab-coverage main:main {SITE_FILES}"


def deploy_coverage(host: Host, token: str, runs: str, artifacts: str, push: str) -> str:
    build = host.home / "coverage"
    build.mkdir(exist_ok=True)
    for name in ("Dockerfile", "coverage.conf"):
        shutil.copy(AUTODEPLOY.parents[1] / "coverage" / name, build / name)
    site = host.home / "coverage-site.zip"
    with zipfile.ZipFile(site, "w") as archive:
        archive.writestr("index.html", "<h1>coverage</h1>")
        archive.writestr("badges/tests.svg", "<svg/>")
    environment = {"TOKEN": token, "RUNS": runs, "ARTIFACTS": artifacts, "ZIP": str(site), "PUSH": push}
    return host.run(f"{COVERAGE_FAKES}\ndeploy_coverage", environment)


def test_the_coverage_site_of_main_s_latest_green_run_is_pushed_once(host: Host) -> None:
    said = deploy_coverage(host, "read-token", GREEN_RUN, COVERAGE_SITE, "ok")
    assert "coverage-site 7 deployed" in said
    assert host.calls() == [PUSHED]
    deploy_coverage(host, "read-token", GREEN_RUN, COVERAGE_SITE, "ok")
    assert len(host.calls()) == 1


def test_a_failed_coverage_push_is_retried_at_the_next_run(host: Host) -> None:
    said = deploy_coverage(host, "read-token", GREEN_RUN, COVERAGE_SITE, "failing")
    assert "deploy of coverage-site 7 failed" in said
    deploy_coverage(host, "read-token", GREEN_RUN, COVERAGE_SITE, "ok")
    assert len(host.calls()) == 2


@pytest.mark.parametrize(
    ("token", "runs", "artifacts", "reason"),
    [
        ("", GREEN_RUN, COVERAGE_SITE, "GITHUB_TOKEN_READ could not be read"),
        ("read-token", "not json", COVERAGE_SITE, "GitHub did not answer"),
        ("read-token", "[]", COVERAGE_SITE, ""),
        ("read-token", GREEN_RUN, '[{"id": 7, "expired": true}]', ""),
        ("read-token", GREEN_RUN, "[]", ""),
    ],
)
def test_no_coverage_site_is_pushed_without_the_token_a_green_run_or_a_live_artifact(
    host: Host, token: str, runs: str, artifacts: str, reason: str
) -> None:
    said = deploy_coverage(host, token, runs, artifacts, "ok")
    assert reason in said
    assert host.calls() == []


DOCS_FAKES = """
ssh() { echo "${*:4}" >>"${CALLS}"; [[ "${REBUILD}" == ok ]]; }
"""


def refresh_docs(host: Host, rebuild: str) -> str:
    return host.run(f"{DOCS_FAKES}\nrefresh_docs", {"REBUILD": rebuild})


def test_the_docs_rebuild_once_an_hour_with_a_new_build_argument_for_fresh_numbers(host: Host) -> None:
    said = refresh_docs(host, "ok")
    clear, add, rebuild = host.calls()
    assert (clear, rebuild) == (f"docker-options:clear {DOCS} build", f"ps:rebuild {DOCS}")
    assert add.startswith(f"docker-options:add {DOCS} build --build-arg NUMBERS_HOUR=")
    assert f"{DOCS}: rebuilt with the hourly numbers" in said
    refresh_docs(host, "ok")
    assert len(host.calls()) == 3


def test_a_docs_deploy_within_the_hour_already_brought_fresh_numbers(host: Host) -> None:
    host.stamp(DOCS, "deployed").write_text(GOOD, encoding="utf-8")
    refresh_docs(host, "ok")
    assert host.calls() == []


def test_a_failed_docs_rebuild_waits_for_the_next_hour(host: Host) -> None:
    said = refresh_docs(host, "failing")
    assert f"{DOCS}: the hourly rebuild failed, see {DOCS}.deploy.log" in said
    refresh_docs(host, "failing")
    assert host.calls() == [f"docker-options:clear {DOCS} build"]


@pytest.mark.parametrize("app", ["www", "stream"])
def test_every_vite_build_gets_the_game_list_its_config_reads(app: str) -> None:
    dockerfile = (AUTODEPLOY.parents[1] / app / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY src/retrospeedlab/games/collection.yaml /src/retrospeedlab/games/collection.yaml" in dockerfile

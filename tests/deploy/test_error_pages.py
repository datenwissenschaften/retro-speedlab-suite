import re
import subprocess
from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then, when

scenarios("features/error_pages.feature")

DEPLOY = Path(__file__).parents[2] / "deploy"
ERRORS = DEPLOY / "errors"
LIBRARY = "/usr/local/lib/dokku-error-pages"
HOOK = "/etc/apt/apt.conf.d/99dokku-error-pages"
DOKKU_ERRORS = "/var/lib/dokku/data/nginx-vhosts/dokku-errors"
SITE = "/etc/nginx/conf.d/wildcard-404.conf.new"
PAGES = ("400-error.html", "404-error.html", "500-error.html", "502-error.html")
SERVERS = ("alpha", "beta")
STOCK = "<h2>The page you were looking for doesn't exist.</h2>"
FAKE_SSH = """#!/usr/bin/env bash
server="$1"
shift
command="$*"
printf '%s %s\\n' "${server}" "${command}" >>"${CALLS}"
target="${command##* }"
if [[ "${command}" == *" /dev/stdin "* ]]; then
    mkdir -p "${FILES}/${server}$(dirname "${target}")"
    cat >"${FILES}/${server}${target}"
else
    cat >/dev/null
fi
"""


def run_setup(tmp_path: Path, script: Path, arguments: list[str], environment: dict[str, str]) -> Path:
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "ssh").write_text(FAKE_SSH, encoding="utf-8")
    (tmp_path / "bin" / "ssh").chmod(0o755)
    files = tmp_path / "files"
    done = subprocess.run(
        ["bash", str(script), *arguments],
        capture_output=True,
        text=True,
        check=False,
        env={
            "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin",
            "CALLS": str(tmp_path / "calls"),
            "FILES": str(files),
            **environment,
        },
    )
    assert done.returncode == 0, done.stderr
    return files


def installed(files: Path, server: str, path: str) -> str:
    return (files / server / path.lstrip("/")).read_text(encoding="utf-8")


@when("the setup installs the error pages on two servers", target_fixture="files")
def setup_installs(tmp_path: Path) -> Path:
    return run_setup(tmp_path, ERRORS / "setup.sh", list(SERVERS), {})


@then("each server keeps my 400, 404, 500 and 502 pages next to the restore script")
def keeps_pages(files: Path) -> None:
    for server in SERVERS:
        for page in PAGES:
            assert installed(files, server, f"{LIBRARY}/{page}") == (ERRORS / page).read_text(encoding="utf-8")
        assert installed(files, server, f"{LIBRARY}/restore.sh").startswith("#!/bin/sh")


@then("each server runs the restore script after every package manager run")
def hooks_restore(files: Path) -> None:
    for server in SERVERS:
        assert f'DPkg::Post-Invoke {{ "{LIBRARY}/restore.sh"; }};' in installed(files, server, HOOK)


@then("each server restored the pages once during the setup")
def restored_once(tmp_path: Path) -> None:
    calls = (tmp_path / "calls").read_text(encoding="utf-8").splitlines()
    for server in SERVERS:
        assert calls.count(f"{server} sudo {LIBRARY}/restore.sh") == 1


def kept_server(tmp_path: Path) -> Path:
    library = tmp_path / "library"
    library.mkdir()
    for page in PAGES:
        (library / page).write_text((ERRORS / page).read_text(encoding="utf-8"), encoding="utf-8")
    script = (
        (ERRORS / "restore.sh")
        .read_text(encoding="utf-8")
        .replace(DOKKU_ERRORS, (tmp_path / "dokku-errors").as_posix())
    )
    (library / "restore.sh").write_text(script, encoding="utf-8")
    (library / "restore.sh").chmod(0o755)
    return library


@given("a server that kept my pages and whose Dokku update wrote its stock pages", target_fixture="library")
def stock_pages(tmp_path: Path) -> Path:
    (tmp_path / "dokku-errors").mkdir()
    for page in PAGES:
        (tmp_path / "dokku-errors" / page).write_text(STOCK, encoding="utf-8")
    return kept_server(tmp_path)


@given("a server that kept my pages and has no Dokku", target_fixture="library")
def no_dokku(tmp_path: Path) -> Path:
    return kept_server(tmp_path)


@when("the package manager finishes")
def package_manager_finishes(library: Path) -> None:
    hook = (ERRORS / "apt-hook.conf").read_text(encoding="utf-8").replace("{{LIBRARY}}", library.as_posix())
    command = re.search(r'DPkg::Post-Invoke \{ "([^"]+)"; \};', hook)
    assert command is not None, hook
    done = subprocess.run(["sh", "-c", command.group(1)], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr


@then("Dokku serves my pages again")
def serves_my_pages(tmp_path: Path) -> None:
    for page in PAGES:
        served = (tmp_path / "dokku-errors" / page).read_text(encoding="utf-8")
        assert served == (ERRORS / page).read_text(encoding="utf-8")


@then("no error pages folder appears")
def no_folder(tmp_path: Path) -> None:
    assert not (tmp_path / "dokku-errors").exists()


@when("the setup serves the not-found page for unknown subdomains", target_fixture="files")
def certs_setup(tmp_path: Path) -> Path:
    return run_setup(
        tmp_path, DEPLOY / "certs" / "setup.sh", [], {"MAIN_SERVER": "mado", "OWNER_EMAIL": "owner@example.com"}
    )


@then(parsers.parse("the not-found page of {domain}'s unknown subdomains links to https://www.{home}/"))
def links_home(files: Path, domain: str, home: str) -> None:
    assert home == domain
    blocks = installed(files, "mado", SITE).split("server {")
    block = next(block for block in blocks if f"server_name *.{domain};" in block and "listen 443" in block)
    location = re.search(r"location = /404-error\.html \{([^}]*)\}", block)
    assert location is not None, block
    assert f"sub_filter 'href=\"/\"' 'href=\"https://www.{domain}/\"';" in location.group(1)


@when(parsers.parse("a visitor gets the {code} page"), target_fixture="page")
def visitor_gets(code: str) -> str:
    return (ERRORS / f"{code}-error.html").read_text(encoding="utf-8")


@then(parsers.parse("the page shows a robot arm {scene}"))
def shows_robot(page: str, scene: str) -> None:
    assert ".scene { display: block;" in page
    illustration = re.search(
        r'<svg class="scene"[^>]*aria-label="An automated robot arm ([^"]+)">(.*?)</svg>', page, re.S
    )
    assert illustration, "the page has no robot scene"
    assert illustration.group(1) == scene
    assert 'class="link"' in illustration.group(2), "the scene has no robot arm"

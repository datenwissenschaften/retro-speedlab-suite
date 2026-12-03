import hashlib
from dataclasses import dataclass
from pathlib import Path

import httpx
import pyxel

PYXEL_VERSION = "3.0.1"
PYODIDE_VERSION = "314.0.7"
PYXEL_URL = f"https://kitao.dev/pyxel/{PYXEL_VERSION}"
PYODIDE_URL = f"https://kitao.dev/pyxel/pyodide/v{PYODIDE_VERSION}"
PACKAGES_URL = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full"
PYODIDE = f"pyodide/v{PYODIDE_VERSION}"
SCRIPT = "pyxel.js"
DOWNLOAD_TIMEOUT_SECONDS = 60
REMOTE_TO_SELF_HOSTED = {
    "const PYODIDE_URL = `https://kitao.dev/pyxel/pyodide/v${PYODIDE_VERSION}/pyodide.js`;": (
        "const PYODIDE_URL = new URL(`pyodide/v${PYODIDE_VERSION}/pyodide.js`, document.currentScript.src).href;"
    ),
    "const PYODIDE_PACKAGE_URL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;": (
        "const PYODIDE_PACKAGE_URL = new URL(`pyodide/v${PYODIDE_VERSION}/`, document.currentScript.src).href;"
    ),
}


@dataclass(slots=True, frozen=True)
class PinnedFile:
    url: str
    path: str
    sha256: str


PINNED_FILES = (
    *(
        PinnedFile(f"{PYXEL_URL}/{file}", file, sha256)
        for file, sha256 in (
            (SCRIPT, "0ecaf7fae8db9b673d902746f724b799c7731babfc6d9774e9ad08829b625ab4"),
            ("pyxel.css", "acc47e56cbca83b559e31118b1fb954cb59e961ac90149ed1d21a1b0e0e7ce49"),
            ("import_hook.py", "df5c581bbdcdd48398eeae836ca9e5832bf0f201ea292614ae649b804333a89e"),
            (
                f"pyxel-{PYXEL_VERSION}-cp311-abi3-pyemscripten_2026_0_wasm32.whl",
                "aca328521047d15f11a0be4f4f73218b3fb2f9b8cdbd6e025a2e2ff22636be2e",
            ),
            ("images/pyxel_icon_64x64.ico", "62280f322d64fc702441b5216477c5b5b3f3045916eb3936e88ddd37d8dda02c"),
            ("images/pyxel_logo_76x32.png", "4272ab5584a292162215b4db039ac028b362a05c8d53077e315ff3e3409786d3"),
            ("images/touch_to_start_114x14.png", "fb7b2c53cb9cb72ef1921094cd375723e64feed3a1b8d4d12c96694847d7305a"),
            ("images/click_to_start_114x14.png", "05eaccb3b2d44225b3b8b90657d664c07abfe495336c7a8af50049886383f48c"),
            ("images/gamepad_cross_98x98.png", "cf97365abfe0a9d4221e4300c21040fb0640fd4e18c4a5ef5a40bcb2e02a9b7e"),
            ("images/gamepad_button_98x98.png", "d5e3a83196ec9c5cdf953825c6b7b416f9a9c54921554578e2de3d1d5bb6d9d5"),
            ("images/gamepad_menu_92x26.png", "33a576bf3e6e4f0ca3dba491d86ed66c8e983dabc43a59a4e3338ba33f354309"),
        )
    ),
    *(
        PinnedFile(f"{PYODIDE_URL}/{file}", f"{PYODIDE}/{file}", sha256)
        for file, sha256 in (
            ("pyodide.js", "3141b814715a72e59b51b1b18b9ceae5bf19f7c852417e431bb0a34feadf825c"),
            ("pyodide.asm.mjs", "f7cdc8ece80678ceb712f8e65ebe6d3a83203a180c399865f49612a051693635"),
            ("pyodide.asm.wasm", "cc36e3cab04fdfc9a63ff13eb52eae2b911bf46c025cc7b281f394bd3de1d5e6"),
            ("python_stdlib.zip", "fa1957e5777068fc4f7437f96d860ae2fbe9c19732ba06c84e004ec16dd7dd7a"),
            ("pyodide-lock.json", "5dc2fc119108bc148c7457dc86e7675b5c87e1cafd420b9c34c1eaef7b36c010"),
        )
    ),
    PinnedFile(
        f"{PACKAGES_URL}/numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl",
        f"{PYODIDE}/numpy-2.4.6-cp314-cp314-pyemscripten_2026_0_wasm32.whl",
        "a292c1f5d7d8a2208cd5e94fc467604c131cabcd2fc14fed6eefde121e7fabdf",
    ),
)


def verified(client: httpx.Client, pinned: PinnedFile) -> bytes:
    content = client.get(pinned.url).raise_for_status().content
    digest = hashlib.sha256(content).hexdigest()
    if digest != pinned.sha256:
        raise ValueError(f"{pinned.url} has SHA-256 {digest}, not the pinned {pinned.sha256}")
    return content


def self_hosted(script: str) -> str:
    for remote, local in REMOTE_TO_SELF_HOSTED.items():
        if remote not in script:
            raise ValueError(f"{SCRIPT} no longer declares {remote}")
        script = script.replace(remote, local)
    return script


def install_launcher(output: Path) -> Path:
    if pyxel.VERSION != PYXEL_VERSION:
        raise ValueError(f"Pyxel {pyxel.VERSION} has no pinned browser launcher, only {PYXEL_VERSION}")
    with httpx.Client(timeout=DOWNLOAD_TIMEOUT_SECONDS) as client:
        for pinned in PINNED_FILES:
            target = output / pinned.path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(verified(client, pinned))
    script = output / SCRIPT
    script.write_text(self_hosted(script.read_text(encoding="utf-8")), encoding="utf-8")
    return script

from pathlib import Path

from retrospeedlab.addresses import UMAMI_URL
from retrospeedlab.arcade import itch
from retrospeedlab.arcade.site import SITE_TRACKING, TRACKING_SCRIPT

ROOT = Path(__file__).parents[2]
SCRIPT = ROOT / "src" / "retrospeedlab" / "arcade" / TRACKING_SCRIPT
NGINX = (ROOT / "deploy" / "site" / "site.conf", ROOT / "deploy" / "www" / "www.conf")


def test_every_page_loads_umami_from_the_one_tracking_host() -> None:
    assert f'data-tracker="{UMAMI_URL}"' in SITE_TRACKING.tag("", "comet_courier")
    assert "https://" not in SCRIPT.read_text(encoding="utf-8")
    assert f"script-src 'self' 'unsafe-eval' {UMAMI_URL};" in itch.POLICY
    assert all(UMAMI_URL in conf.read_text(encoding="utf-8") for conf in NGINX)

import re
from pathlib import Path

from retrospeedlab.lake.sources.umami import GAMES_WEBSITE

ROOT = Path(__file__).parents[2]
TOOLS = (ROOT / "deploy/lake/lan/tools/index.html").read_text(encoding="utf-8")
WWW_WEBSITE = re.findall(r"umamiWebsiteId = '([^']+)'", (ROOT / "web/site/tracking/analytics.ts").read_text())[0]
# the views Umami 3 opens for one website; it keeps no list of saved reports
VIEW = re.compile(r'"\{\{UMAMI_URL\}\}/websites/([^/"]+)/?([a-z]*)"')


def test_the_umami_links_open_views_of_the_websites_the_sites_track_into() -> None:
    assert '"{{UMAMI_URL}}/reports"' not in TOOLS
    assert set(VIEW.findall(TOOLS)) == {
        (WWW_WEBSITE, "utm"),
        (WWW_WEBSITE, "compare"),
        (WWW_WEBSITE, ""),
        (GAMES_WEBSITE, "events"),
    }

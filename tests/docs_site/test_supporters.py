from datetime import UTC, datetime

from retrospeedlab.docs_site.cells import Tile
from retrospeedlab.docs_site.payloads import Supporter, Supporters
from retrospeedlab.docs_site.supporters import supporters_table, supporters_tile

NOW = datetime(2026, 11, 15, 12, 0, tzinfo=UTC)
AT = datetime(2026, 11, 15, 11, 48, tzinfo=UTC)


def test_public_supporters_show_with_their_deed_and_how_long_ago() -> None:
    supporters = Supporters(
        payments=5,
        supporters=[
            Supporter(name="Ada", message="Go fast", kind="Subscription", at=AT),
            Supporter(name="Bo", message=None, kind="Donation", at=AT),
        ],
    )
    assert supporters_table(supporters, NOW).rows == [
        ["Ada", "became a monthly supporter", "12 min ago", "Go fast"],
        ["Bo", "bought the lab a coffee", "12 min ago", "—"],
    ]


def test_the_ko_fi_payments_make_a_tile_that_invites_the_first_one() -> None:
    assert supporters_tile(Supporters(payments=1234, supporters=[])) == Tile(
        "Ko-fi support", "1,234", "payments so far"
    )
    assert supporters_tile(Supporters(payments=0, supporters=[])).detail == "be the first supporter"

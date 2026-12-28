from retrospeedlab.addresses import API_URL
from retrospeedlab.experiments import EXPERIMENTS
from retrospeedlab.lake.sources.http import client, get_json

SHIPPED = "/engagement/variants/shipped"


# the backend keeps every winner it shipped, even once the lake's window no longer holds the blocks that chose it
def shipped_winners() -> dict[str, str]:
    with client(API_URL, {}) as session:
        found: dict[str, str] = get_json(session, SHIPPED, {})
    return {name: winner for name, winner in found.items() if name in EXPERIMENTS}

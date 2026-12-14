import asyncio
from collections.abc import Callable
from datetime import datetime

import httpx
from deltalake.exceptions import DeltaError
from loguru import logger
from sqlalchemy.exc import SQLAlchemyError

from retrospeedlab.retry import transient

from ..database import utc_now
from .bugsink import BugsinkAlerts
from .checks import evaluate
from .finding import recovered
from .readings import Readings
from .rules import Rules

EXPECTED = (httpx.HTTPError, DeltaError, SQLAlchemyError, KeyError, ValueError, OSError)


class AlertWatch:
    def __init__(self, rules: Rules, gather: Callable[[datetime], Readings], bugsink: BugsinkAlerts) -> None:
        self.rules = rules
        self.gather = gather
        self.bugsink = bugsink

    async def check(self, now: datetime) -> None:
        readings = await asyncio.to_thread(self.gather, now)
        evaluated = evaluate(self.rules, readings)
        open_alerts = await self.bugsink.open_alerts()
        for findings in evaluated.values():
            for finding in findings:
                await self.bugsink.report(finding, now)
                if finding.key not in open_alerts:
                    logger.info(f"Alert {finding.title}: {finding.cause}")
        for key in recovered(set(open_alerts), evaluated):
            await self.bugsink.resolve(open_alerts[key])
            logger.info(f"Alert {key[0]} resolved for {key[1]}")


async def watch_alerts(watch: AlertWatch, seconds: int) -> None:
    while True:
        await asyncio.sleep(seconds)
        try:
            await watch.check(utc_now())
        except EXPECTED as error:
            if transient(error):
                logger.warning(f"The alert watch retries next round after {error!r}")
            else:
                logger.error(f"The alert watch failed: {error!r}")

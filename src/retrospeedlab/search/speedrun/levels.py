import multiprocessing
from functools import partial
from multiprocessing.process import BaseProcess
from pathlib import Path

from loguru import logger

from retrospeedlab.search.route.paths import route_path
from retrospeedlab.search.settings import load_config
from retrospeedlab.search.speedrun.movie import Segment, frames
from retrospeedlab.search.speedrun.polish import Polisher
from retrospeedlab.search.speedrun.practice import practised, write_practice_route
from retrospeedlab.search.speedrun.prior import PRIOR_FILE, write_prior
from retrospeedlab.search.speedrun.rebase import join
from retrospeedlab.search.speedrun.reel import Reel
from retrospeedlab.search.speedrun.routes import FULL_RUN, Leg, Part, Routes, finished, load_progress, save_progress
from retrospeedlab.search.speedrun.run import Tas, frontier_workers, never_rest, search_pools, tas_run
from retrospeedlab.search.speedrun.runner import Start
from retrospeedlab.search.speedrun.versions import retire_other_major
from retrospeedlab.search.workflow.wrapper import WrapperClass


def behind(stitched: list[Segment], record: list[Segment]) -> bool:
    return bool(record) and (not finished(stitched, None) or frames(record) < frames(stitched))


class LevelTrainer:
    def __init__(self, tas: Tas, routes: Routes, power_on: Start, reel: Reel) -> None:
        self.tas = tas
        self.reel = reel
        self.routes = routes
        self.power_on = power_on
        if not routes.path.is_file():
            routes.split(load_progress(routes.progress) or tas.record.segments, power_on)
            save_progress(routes.progress, [], routes.version)
        elif behind(routes.stitched(), tas.record.segments):
            logger.info(
                f"The record in {frames(tas.record.segments)} frames is faster than the levels in"
                f" {frames(routes.stitched())} frames; it splits into the levels again"
            )
            routes.split(tas.record.segments, power_on)

    def leg(self, part: Part) -> Leg:
        entry = self.routes.entry(part, self.power_on)
        if entry is None:
            raise RuntimeError(f"{part.name} has no start yet: the part before it is not beaten")
        return Leg(part.name, entry, part.exit)

    def unbeaten(self) -> list[Part]:
        join(self.tas.runner, self.routes)
        return [part for part in self.routes.parts if not finished(self.routes.segments(part.name), part.exit)]

    def share_practice(self) -> None:
        done = practised(self.tas.runner, self.routes)
        write_practice_route(self.tas.runner, self.routes, route_path(self.tas.settings), done)
        write_prior(self.tas.runner, self.routes, self.tas.output / PRIOR_FILE)
        self.tas.feed.practised(done)
        self.reel.show()

    def rest(self, polisher: Polisher, part: Part) -> bool:
        self.tas.feed.practised(practised(self.tas.runner, self.routes))
        return polisher.rest(part)

    def beat_levels(self) -> None:
        self.share_practice()
        polisher = Polisher(self.tas, 0)
        while unbeaten := self.unbeaten():
            part = unbeaten[0]
            self.tas.extend(self.leg(part), self.routes.segments(part.name), None, partial(self.rest, polisher, part))
            self.share_practice()
        self.tas.stuck_file.unlink(missing_ok=True)
        logger.info(f"All {len(self.routes.parts)} parts are beaten one after the other")

    def retrain(self) -> None:
        polisher = Polisher(self.tas, 0)
        for part in self.routes.parts:
            self.tas.improve(self.leg(part), self.routes.segments(part.name))
            polisher.polish(part, None)
        self.share_practice()

    def full_run(self) -> None:
        leg = Leg(FULL_RUN, self.power_on, None)
        progress, record = load_progress(self.routes.progress), self.tas.record.segments
        segments = record if behind(progress, record) else progress or self.routes.stitched()
        self.tas.improve(leg, self.tas.extend(leg, segments, None, never_rest))

    def forever(self) -> None:
        self.beat_levels()
        while True:
            self.retrain()
            self.full_run()


def start_policy(wrapper: WrapperClass, config: Path) -> BaseProcess:
    from retrospeedlab.search.policy.trainer import train_policy_forever

    trainer = multiprocessing.get_context("spawn").Process(
        target=train_policy_forever, args=(wrapper, config), name="policy", daemon=False
    )
    trainer.start()
    logger.info(f"The policy trains with PPO in process {trainer.pid}")
    return trainer


def search_forever(wrapper: WrapperClass, config: Path) -> None:
    settings = load_config(config)
    with search_pools(frontier_workers(settings), settings.speedrun.polishers) as (pool, polishing):
        tas = tas_run(wrapper, config, pool, polishing)
        reel = Reel(settings, tas.feed, tas.runner, tas.routes)
        LevelTrainer(tas, tas.routes, tas.runner.power_on(), reel).forever()


def speedrun_forever(wrapper: WrapperClass, config: Path) -> None:
    settings = load_config(config)
    retire_other_major(settings, config.parent)
    trainer = start_policy(wrapper, config) if settings.speedrun.policy else None
    try:
        search_forever(wrapper, config)
    except Exception:
        logger.exception("The search raised and stops")
        raise
    finally:
        stop_policy(trainer)


def stop_policy(trainer: BaseProcess | None) -> None:
    if trainer is None:
        return
    logger.info("The search stopped, so the policy stops too")
    trainer.terminate()

import httpx
import msgspec

from retrospeedlab.docs_site.payloads import (
    Engagement,
    EstimatedMetric,
    Game,
    LabExperiment,
    LabRunSummary,
    LabTraceRun,
    LabTraces,
    Platform,
    PromotionDimension,
    PromotionVariant,
    Supporters,
    TechStack,
)

UNREADABLE = (httpx.HTTPError, msgspec.ValidationError)


class Api:
    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self._answers: dict[str, bytes | httpx.HTTPError] = {}

    def answer(self, path: str) -> bytes:
        if path not in self._answers:
            self._answers[path] = self._ask(path)
        found = self._answers[path]
        if isinstance(found, httpx.HTTPError):
            raise found
        return found

    def _ask(self, path: str) -> bytes | httpx.HTTPError:
        try:
            return self._client.get(path).raise_for_status().content
        except httpx.HTTPError as failure:
            return failure


def platform(api: Api) -> Platform:
    return msgspec.json.decode(api.answer("/lakehouse/platform"), type=Platform)


def engagement(api: Api) -> Engagement:
    return msgspec.json.decode(api.answer("/lakehouse/engagement"), type=Engagement)


def lab_experiments(api: Api) -> list[LabExperiment]:
    return msgspec.json.decode(api.answer("/lakehouse/experiments"), type=list[LabExperiment])


def supporters(api: Api) -> Supporters:
    return msgspec.json.decode(api.answer("/lakehouse/supporters"), type=Supporters)


def bandit(api: Api) -> EstimatedMetric | None:
    return msgspec.json.decode(api.answer("/lakehouse/bandit"), type=EstimatedMetric | None)


def promotion_dimensions(api: Api) -> list[PromotionDimension]:
    return msgspec.json.decode(api.answer("/lakehouse/promotion/dimensions"), type=list[PromotionDimension])


def promotion_variants(api: Api) -> list[PromotionVariant]:
    return msgspec.json.decode(api.answer("/lakehouse/promotion"), type=list[PromotionVariant])


def lab_traces(api: Api) -> list[LabTraceRun]:
    return msgspec.json.decode(api.answer("/lakehouse/lab-traces"), type=LabTraces).runs


def tech_stack(api: Api) -> TechStack:
    return msgspec.json.decode(api.answer("/tech-stack"), type=TechStack)


def games(api: Api) -> list[Game]:
    return msgspec.json.decode(api.answer("/games"), type=list[Game])


def titles(api: Api) -> dict[str, str]:
    return {game.slug: game.title for game in games(api)}


def lab_runs(api: Api) -> list[LabRunSummary]:
    return [
        run
        for game in games(api)
        for run in msgspec.json.decode(api.answer(f"/games/{game.slug}/lab-runs"), type=list[LabRunSummary])
    ]

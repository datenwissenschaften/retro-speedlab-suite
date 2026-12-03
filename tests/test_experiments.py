import re
from pathlib import Path

from retrospeedlab.experiments import EXPERIMENTS, Scope

SITE_VARIANTS = Path(__file__).parents[1] / "web" / "site" / "engagement" / "variants.ts"
LISTED = re.compile(r"^  (\w+): \[([^\]]*)\],$", re.MULTILINE)


def test_the_site_runs_its_experiments_with_exactly_the_variants_of_experiments_py() -> None:
    listed = {
        name: tuple(variant.strip().strip("'") for variant in variants.split(","))
        for name, variants in LISTED.findall(SITE_VARIANTS.read_text(encoding="utf-8"))
    }

    assert listed
    assert {name: EXPERIMENTS[name].variants for name in listed} == listed
    assert all(EXPERIMENTS[name].scope is Scope.VISIT for name in listed)

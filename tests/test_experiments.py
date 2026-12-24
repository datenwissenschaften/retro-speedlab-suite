import re
from pathlib import Path

from retrospeedlab.experiments import EXPERIMENTS, PLAIN_NAMES, Scope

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


def test_every_experiment_and_variant_has_a_plain_name_for_the_owner() -> None:
    assert PLAIN_NAMES.keys() == EXPERIMENTS.keys()
    for name, experiment in EXPERIMENTS.items():
        plain = PLAIN_NAMES[name]
        assert plain.variants.keys() == set(experiment.variants), name
        assert "_" not in plain.now + plain.why + "".join(plain.variants.values()), name

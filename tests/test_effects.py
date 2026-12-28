import numpy as np
import pandas as pd
import pytest

from emailtest.effects import (
    Estimate,
    capped_order_effects,
    customers_needed,
    effect,
    fairness_checks,
    split_the_gain,
)
from emailtest.targeting import (
    CHOICES,
    compare_combinations,
    compare_rules,
    predict_spend,
    spend_under,
)


def fake_test(seed: int, n: int) -> pd.DataFrame:
    """The men's email doubles the buying rate, from 10% to 20%. The women's does nothing."""
    rng = np.random.default_rng(seed)
    mens, womens = rng.integers(0, 2, n), rng.integers(0, 2, n)
    arm = rng.choice(CHOICES, n)
    bought = rng.random(n) < np.where(arm == "mens", 0.20, 0.10)
    return pd.DataFrame(
        {
            "arm": arm,
            "recency": rng.integers(1, 13, n),
            "history": rng.gamma(2, 100, n),
            "mens": mens,
            "womens": womens,
            "newbie": rng.integers(0, 2, n),
            "zip_code": rng.choice(["Urban", "Rural"], n),
            "channel": rng.choice(["Web", "Phone"], n),
            "bought_before": np.where(mens, "Men's only", "Women's only"),
            "conversion": bought.astype(int),
            "spend": bought * 50.0,
        }
    )


@pytest.fixture(scope="module")
def test_data():
    return fake_test(seed=0, n=30_000)


def test_ranges_hold_the_true_effect_about_95_percent_of_the_time():
    """One simulated test can miss by luck, so check many. The true effects are $5 and $0."""
    hits = []
    for seed in range(100):
        data = fake_test(seed, n=3_000)
        for email, truth in (("mens", 5), ("womens", 0)):
            estimate = effect(data, email, "spend")
            hits.append(estimate.low < truth < estimate.high)
    assert 0.90 <= np.mean(hits) <= 0.99


def test_fair_split_passes_and_broken_split_fails(test_data):
    assert fairness_checks(test_data).min() > 0.001
    kept = (test_data["arm"] != "mens") | (test_data.index % 10 != 0)
    assert fairness_checks(test_data[kept])["group sizes"] < 0.001


def test_gain_parts_add_up_to_the_plain_difference(test_data):
    means = test_data.groupby("arm")["spend"].mean()
    parts = split_the_gain(test_data, "mens")
    assert sum(parts.values()) == pytest.approx(means["mens"] - means["none"])
    assert parts["bigger orders"] == pytest.approx(0)


def test_cap_removes_a_gain_that_comes_from_a_few_big_orders(test_data):
    """Ten huge orders look like a gain from the women's email, which does nothing here."""
    lucky = test_data.index[test_data["arm"] == "womens"][:10]
    data = test_data.assign(spend=test_data["spend"].mask(test_data.index.isin(lucky), 5_000))
    assert effect(data, "womens", "spend").value > 4
    capped = capped_order_effects(data, "womens", caps=(50,)).loc[50]
    assert capped["orders_cut"] == 10
    assert capped["low"] < 0 < capped["high"]


def test_rule_value_is_right_even_when_predictions_are_bad(test_data):
    nonsense = np.full((len(test_data), 3), 99.0)
    value = spend_under(test_data, np.full(len(test_data), "mens"), nonsense).mean()
    assert value == pytest.approx(10, abs=0.5)


def test_model_learns_to_send_the_email_that_works(test_data):
    table = compare_rules(test_data, predict_spend(test_data))
    assert table.loc["Model picks for each customer", "gap"] == pytest.approx(0, abs=0.1)
    assert table.loc["No email", "high"] < 0


def test_every_plan_is_compared_and_none_beats_the_best_email(test_data):
    plans = compare_combinations(test_data, predict_spend(test_data))
    assert len(plans) == 27
    assert plans.loc[("mens", "mens", "mens"), "gap"] == 0
    assert plans.loc[("none", "womens", "none"), "high"] < 0
    assert not (plans["low"] > 0).any()


def test_estimate_and_sample_size():
    assert Estimate(1.96, 1).p_value == pytest.approx(0.05, abs=0.001)
    assert customers_needed(spread=10, gain=1) == pytest.approx(1570, abs=2)

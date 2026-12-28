"""The main numbers in the README have to match docs/results.json."""

import json

from emailtest.data import ROOT

README = (ROOT / "README.md").read_text("utf-8")
RESULTS = json.loads((ROOT / "docs" / "results.json").read_text("utf-8"))


def test_gain_matches_the_results():
    everyone = RESULTS["effects"][0]
    mens = everyone["mens"]
    assert f"**${mens['effect']:.2f}** per customer in two weeks" in README
    assert f"range of ${mens['low']:.2f} to ${mens['high']:.2f}" in README


def test_gain_came_from_more_buyers():
    parts = RESULTS["gain_parts"]
    assert parts["more buyers"] > 0.95 * sum(parts.values())
    assert "Nearly all of that came from more people buying" in README


def test_gain_survives_capping_big_orders():
    capped = {row["cap"]: row for row in RESULTS["capped_orders"]}
    assert all(row["low"] > 0 for row in capped.values())
    row = capped[200]
    assert f"Counting no order above $200 cuts the gain to ${row['effect']:.2f}" in README
    assert f"range of ${row['low']:.2f} to ${row['high']:.2f}" in README


def test_mens_email_worked_on_buyers_of_womens_clothing():
    groups = {row["group"]: row for row in RESULTS["effects"]}
    assert groups["Bought only women's"]["mens"]["low"] > 0
    assert "worked even on people who had only bought women's clothing" in README


def test_no_plan_clearly_beats_one_email():
    assert len(RESULTS["rules"]) == 27
    assert not any(plan["low"] > 0 for plan in RESULTS["rules"].values())
    assert "None clearly beat the men's email to everyone" in README


def test_sample_size_matches_the_results():
    needed = RESULTS["needed_for_a_dollar"] / 0.10**2
    assert f"about {round(needed, -3):,.0f} customers per group" in README

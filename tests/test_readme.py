"""The main numbers in the README have to match docs/results.json."""

import json

from emailtest.data import ROOT

README = (ROOT / "README.md").read_text("utf-8")
RESULTS = json.loads((ROOT / "docs" / "results.json").read_text("utf-8"))


def test_gain_matches_the_results():
    mens = RESULTS["mens"]
    assert f"**${mens['effect']:.2f}** per customer in two weeks" in README
    assert f"range of ${mens['low']:.2f} to ${mens['high']:.2f}" in README


def test_no_plan_clearly_beats_one_email():
    assert len(RESULTS["rules"]) == 27
    assert RESULTS["better"] == 0
    assert "None clearly beat the men's email to everyone" in README


def test_sample_size_matches_the_results():
    needed = RESULTS["needed_for_a_dollar"] / 0.10**2
    assert f"about {round(needed, -3):,.0f} customers per group" in README

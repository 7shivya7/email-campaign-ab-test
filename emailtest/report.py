"""Build the interactive page and the one-page memo, with every number taken from the analysis.

Run `python -m emailtest.report`, then print the memo to PDF from a browser. Both hold only
summary numbers, never customer rows.
"""

import json

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from emailtest import effects, targeting
from emailtest.data import ROOT, load
from emailtest.figures import dollars

PAGE = ROOT / "docs" / "index.html"
RESULTS = ROOT / "docs" / "results.json"
MEMO = ROOT / "memo" / "decision_memo.html"

SPLITS = {
    "bought_before": {
        "Men's only": "Bought only men's",
        "Women's only": "Bought only women's",
        "Both": "Bought both",
    },
    "newbie": {1: "New in the past year", 0: "Longer-term customers"},
    "channel": {"Web": "Buys online", "Phone": "Buys by phone", "Multichannel": "Buys both ways"},
}


def effects_by_group(df: pd.DataFrame) -> list[dict]:
    """Extra spend from each email, for everyone and for each kind of customer."""
    groups = [("Everyone", df)]
    for column, names in SPLITS.items():
        groups += [(name, df[df[column] == value]) for value, name in names.items()]
    rows = []
    for name, people in groups:
        row = {"group": name, "customers": len(people)}
        for email in ("mens", "womens"):
            e = effects.effect(people, email, "spend")
            row[email] = {
                "effect": round(e.value, 4),
                "low": round(e.low, 4),
                "high": round(e.high, 4),
            }
        rows.append(row)
    return rows


def numbers() -> dict:
    """Everything the page and the memo quote."""
    df = load()
    predicted = targeting.predict_spend(df)
    comparison = targeting.compare_rules(df, predicted)
    combinations = targeting.compare_combinations(df, predicted)
    past = df["bought_before"].value_counts()
    spread = df.loc[df["arm"] == "mens", "spend"].std()
    return {
        "customers": len(df),
        "rate": df.groupby("arm")[["visit", "conversion", "spend"]].mean().to_dict("index"),
        "mens": effects.effect(df, "mens", "spend"),
        "gain_parts": effects.split_the_gain(df, "mens"),
        "capped": effects.capped_order_effects(df, "mens"),
        "match": comparison.loc["Match past purchases"],
        "model": comparison.loc["Model picks for each customer"],
        "better": int((combinations["low"] > 0).sum()),
        "past": {SPLITS["bought_before"][name]: int(past[name]) for name in targeting.PAST},
        "effects": effects_by_group(df),
        "rules": {"|".join(combo): row for combo, row in combinations.round(4).T.to_dict().items()},
        "needed": effects.customers_needed(spread, gain=0.25),
        "needed_for_a_dollar": effects.customers_needed(spread, gain=1),
    }


def main() -> None:
    found = numbers()
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    env.filters["dollars"] = dollars
    results = {key: found[key] for key in ("effects", "rules", "needed_for_a_dollar")}
    for template, out in (("page.html", PAGE), ("memo.html", MEMO)):
        html = env.get_template(template).render(found, payload=json.dumps(results))
        out.write_text(html, encoding="utf-8")
        print(f"Saved {out.relative_to(ROOT)}")
    # The README quotes these too, but the page doesn't need them
    results["gain_parts"] = {part: round(gain, 4) for part, gain in found["gain_parts"].items()}
    results["capped_orders"] = found["capped"].round(4).reset_index().to_dict("records")
    RESULTS.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

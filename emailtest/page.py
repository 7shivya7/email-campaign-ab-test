"""Write docs/index.html, an interactive page for reading the results without any code.

Run `python -m emailtest.page`. The page holds only summary numbers, never customer rows.
"""

import json

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from emailtest import effects, targeting
from emailtest.data import ROOT, load
from emailtest.memo import dollars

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
            row[email] = {"effect": e.value, "low": e.low, "high": e.high}
        rows.append(row)
    return rows


def numbers() -> dict:
    df = load()
    combinations = targeting.compare_combinations(df, targeting.predict_spend(df))
    spread = df.loc[df["arm"] == "mens", "spend"].std()
    past = df["bought_before"].value_counts()
    return {
        "customers": len(df),
        "buyers": (df.groupby("arm")["conversion"].mean() * 10_000).round().astype(int).to_dict(),
        "mens": effects.effect(df, "mens", "spend"),
        "better": int((combinations["low"] > 0).sum()),
        "past": {SPLITS["bought_before"][name]: int(past[name]) for name in targeting.PAST},
        "payload": {
            "effects": effects_by_group(df),
            "rules": {"|".join(combo): row for combo, row in combinations.T.to_dict().items()},
            # Customers needed shrink with the square of the gain, so one number is enough.
            "needed_for_a_dollar": effects.customers_needed(spread, gain=1),
        },
    }


def main() -> None:
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    env.filters["dollars"] = dollars
    env.filters["json"] = lambda data: json.dumps(json.loads(json.dumps(data), parse_float=_short))
    out = ROOT / "docs" / "index.html"
    out.parent.mkdir(exist_ok=True)
    found = numbers()
    out.write_text(env.get_template("page.html").render(found), encoding="utf-8")
    results = {key: found[key] for key in ("customers", "buyers", "better")}
    results["mens"] = {
        "effect": found["mens"].value,
        "low": found["mens"].low,
        "high": found["mens"].high,
    }
    results |= found["payload"]
    out.with_name("results.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {out.relative_to(ROOT)}")


def _short(number: str) -> float:
    return round(float(number), 4)


if __name__ == "__main__":
    main()

"""Write memo/decision_memo.html, with every number taken from the analysis.

Run `python -m emailtest.memo`, then print the page to PDF from a browser.
"""

from jinja2 import Environment, FileSystemLoader, select_autoescape

from emailtest import effects, targeting
from emailtest.data import ROOT, load

MEMO = ROOT / "memo"


def numbers() -> dict:
    df = load()
    rate = df.groupby("arm")[["visit", "conversion", "spend"]].mean()
    comparison = targeting.compare_rules(df, targeting.predict_spend(df))
    spread = df.loc[df["arm"] == "mens", "spend"].std()
    return {
        "customers": len(df),
        "rate": rate.to_dict("index"),
        "mens": effects.effect(df, "mens", "spend"),
        "womens": effects.effect(df, "womens", "spend"),
        "match": comparison.loc["Match past purchases"],
        "model": comparison.loc["Model picks for each customer"],
        "needed": effects.customers_needed(spread, gain=0.25),
    }


def dollars(value: float, signed: bool = False) -> str:
    sign = "−" if value < 0 else "+" if signed else ""
    return f"{sign}${abs(value):,.2f}"


def main() -> None:
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape())
    env.filters["dollars"] = dollars
    page = env.get_template("memo.html").render(numbers())
    (MEMO / "decision_memo.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()

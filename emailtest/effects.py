"""Was the test fair, and what did each email change?"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.multitest import multipletests

from emailtest.data import OUTCOMES, TRAITS, trait_matrix

Z95 = 1.96


@dataclass(frozen=True)
class Estimate:
    value: float
    error: float  # standard error

    @property
    def low(self) -> float:
        return self.value - Z95 * self.error

    @property
    def high(self) -> float:
        return self.value + Z95 * self.error

    @property
    def p_value(self) -> float:
        return float(2 * stats.norm.sf(abs(self.value / self.error)))


def fairness_checks(df: pd.DataFrame) -> pd.Series:
    """p-values for equal group sizes and matching traits. Tiny values mean a broken split."""
    checks = {"group sizes": stats.chisquare(df["arm"].value_counts()).pvalue}
    for trait in TRAITS:
        if trait == "history":
            groups = [g[trait] for _, g in df.groupby("arm")]
            checks[trait] = stats.kruskal(*groups).pvalue
        else:
            checks[trait] = stats.chi2_contingency(pd.crosstab(df["arm"], df[trait])).pvalue
    return pd.Series(checks, name="p_value")


def effect(df: pd.DataFrame, email: str, outcome: str, control: str = "none") -> Estimate:
    """Average effect of an email, adjusted for customer traits.

    The split was random, so a plain difference is already fair. Adjusting only removes
    noise from groups that differ a little by luck. Each arm gets its own slopes, and
    robust errors cope with spend being zero for almost everyone.
    """
    d = df[df["arm"].isin([email, control])]
    treated = d["arm"].eq(email).to_numpy(float)[:, None]
    traits = trait_matrix(d).dropna(axis="columns").to_numpy()
    design = np.hstack([np.ones_like(treated), treated, traits, traits * treated])
    fit = sm.OLS(d[outcome].to_numpy(float), design).fit(cov_type="HC2")
    return Estimate(fit.params[1], fit.bse[1])


def effect_table(df: pd.DataFrame, emails=("mens", "womens"), outcomes=OUTCOMES) -> pd.DataFrame:
    """Every email and outcome, with p-values corrected for testing several at once."""
    rows = []
    for email in emails:
        for outcome in outcomes:
            e = effect(df, email, outcome)
            base = df.loc[df["arm"] == "none", outcome].mean()
            rows.append([email, outcome, base, e.value, e.low, e.high, e.p_value])
    table = pd.DataFrame(
        rows, columns=["email", "outcome", "no_email", "effect", "low", "high", "p_value"]
    ).set_index(["email", "outcome"])
    table["p_corrected"] = multipletests(table["p_value"], method="holm")[1]
    return table


def spend_effects_by_group(df: pd.DataFrame, column: str) -> pd.DataFrame:
    """Extra spend from each email within each group of `column`."""
    rows = []
    for group, people in df.groupby(column):
        for email, name in (("mens", "men's email"), ("womens", "women's email")):
            e = effect(people, email, "spend")
            rows.append([f"{group}: {name}", email, e.value, e.low, e.high])
    return pd.DataFrame(rows, columns=["label", "arm", "effect", "low", "high"])


def capped_order_effects(df: pd.DataFrame, email: str, caps=(400, 300, 200, 100)) -> pd.DataFrame:
    """Extra spend if no order could count for more than each cap.

    A few big orders can swing an average. If the gain survives the caps, they aren't the cause.
    """
    rows = {}
    for cap in caps:
        e = effect(df.assign(spend=df["spend"].clip(upper=cap)), email, "spend")
        rows[cap] = [int(df["spend"].gt(cap).sum()), e.value, e.low, e.high]
    columns = ["orders_cut", "effect", "low", "high"]
    return pd.DataFrame.from_dict(rows, orient="index", columns=columns).rename_axis("cap")


def split_the_gain(df: pd.DataFrame, email: str) -> dict[str, float]:
    """Divide the extra spend per customer into more buyers and bigger orders."""
    by_arm = df.groupby("arm").agg(buy_rate=("conversion", "mean"), spend=("spend", "mean"))
    order = by_arm["spend"] / by_arm["buy_rate"]
    rate = by_arm["buy_rate"]
    return {
        "more buyers": (rate[email] - rate["none"]) * order["none"],
        "bigger orders": rate[email] * (order[email] - order["none"]),
    }


def customers_needed(spread: float, gain: float, power: float = 0.8) -> int:
    """Customers per group for a test that would notice a gain of this size."""
    z = stats.norm.ppf(0.975) + stats.norm.ppf(power)
    return int(np.ceil(2 * (z * spread / gain) ** 2))

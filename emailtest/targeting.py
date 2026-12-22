"""Would choosing an email for each customer beat sending everyone the same one?"""

from itertools import product

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

from emailtest.data import trait_matrix
from emailtest.effects import Estimate

CHOICES = ["none", "womens", "mens"]
PAST = ["Men's only", "Women's only", "Both"]


def predict_spend(df: pd.DataFrame, folds: int = 5) -> np.ndarray:
    """Expected spend for each customer under each choice, one column per choice.

    One purchase model per email. Orders are about the same size whichever email was sent,
    so predicted spend is the chance of buying times the average order. Each customer is
    scored by models that never saw them.
    """
    x, bought = trait_matrix(df).to_numpy(), df["conversion"].to_numpy()
    arm = df["arm"].to_numpy()
    average_order = df.loc[df["conversion"] == 1, "spend"].mean()
    chance = np.empty((len(df), len(CHOICES)))
    splitter = StratifiedKFold(folds, shuffle=True, random_state=0)
    for train, held_out in splitter.split(x, arm):
        for j, choice in enumerate(CHOICES):
            rows = train[arm[train] == choice]
            model = LogisticRegression(max_iter=1000).fit(x[rows], bought[rows])
            chance[held_out, j] = model.predict_proba(x[held_out])[:, 1]
    return chance * average_order


def rules(df: pd.DataFrame, predicted: np.ndarray) -> dict[str, np.ndarray]:
    """Each rule gives every customer one of CHOICES."""
    n = len(df)
    only_womens = df["bought_before"].eq("Women's only")
    return {
        "Men's email to everyone": np.full(n, "mens"),
        "Match past purchases": np.where(only_womens, "womens", "mens"),
        "Model picks for each customer": np.array(CHOICES)[predicted.argmax(axis=1)],
        "Women's email to everyone": np.full(n, "womens"),
        "No email": np.full(n, "none"),
    }


def spend_under(df: pd.DataFrame, rule: np.ndarray, predicted: np.ndarray) -> np.ndarray:
    """Doubly robust spend per customer if `rule` had been followed.

    Start from the prediction, then correct it with real spend from customers who happened
    to be sent what the rule wants. A third were, so each of them counts three times.
    """
    column = pd.Index(CHOICES).get_indexer(rule)
    guess = predicted[np.arange(len(df)), column]
    followed = df["arm"].to_numpy() == rule
    chance_followed = df["arm"].value_counts(normalize=True)[rule].to_numpy()
    return guess + followed / chance_followed * (df["spend"].to_numpy() - guess)


def compare_rules(
    df: pd.DataFrame, predicted: np.ndarray, against: str = "Men's email to everyone"
) -> pd.DataFrame:
    """Spend per customer for each rule, and the gap to the simplest good one."""
    spend = {name: spend_under(df, r, predicted) for name, r in rules(df, predicted).items()}
    return _gaps(spend, against)


def compare_combinations(df: pd.DataFrame, predicted: np.ndarray) -> pd.DataFrame:
    """All 27 ways to give one of three choices to each past-purchase group.

    The index says what each group in PAST gets, in order.
    """
    group = pd.Index(PAST).get_indexer(df["bought_before"])
    spend = {
        combo: spend_under(df, np.array(combo)[group], predicted)
        for combo in product(CHOICES, repeat=len(PAST))
    }
    return _gaps(spend, against=("mens",) * len(PAST))


def _gaps(spend: dict, against) -> pd.DataFrame:
    """Average spend for each rule and its paired gap to one of them, with a 95% range."""
    rows = {}
    for name, s in spend.items():
        gap = s - spend[against]
        e = Estimate(gap.mean(), gap.std(ddof=1) / np.sqrt(len(gap)))
        rows[name] = {"spend": s.mean(), "gap": e.value, "low": e.low, "high": e.high}
    return pd.DataFrame(rows).T

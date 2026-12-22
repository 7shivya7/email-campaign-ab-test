"""Download and check the Hillstrom email test."""

import hashlib
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

URL = "https://hillstorm1.s3.us-east-2.amazonaws.com/hillstorm_no_indices.csv.gz"
SHA256 = "bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f"
ROOT = Path(__file__).parent.parent
PATH = ROOT / "data" / "hillstrom.csv.gz"

ARMS = {"No E-Mail": "none", "Womens E-Mail": "womens", "Mens E-Mail": "mens"}
OUTCOMES = ["visit", "conversion", "spend"]
TRAITS = ["recency", "history", "mens", "womens", "newbie", "zip_code", "channel"]


def load(path: Path = PATH) -> pd.DataFrame:
    if not path.exists():
        with urllib.request.urlopen(URL, timeout=60) as response:
            content = response.read()
        if hashlib.sha256(content).hexdigest() != SHA256:
            raise ValueError("Downloaded file does not match the expected checksum")
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(content)
    df = pd.read_csv(path)
    if (df["spend"].gt(0) != df["conversion"].eq(1)).any():
        raise ValueError("Every buyer should have spend, and nobody else")
    return df.assign(
        arm=df["segment"].map(ARMS),
        zip_code=df["zip_code"].replace("Surburban", "Suburban"),  # typo in the source
        bought_before=np.select(
            [df["mens"].eq(1) & df["womens"].eq(1), df["mens"].eq(1)],
            ["Both", "Men's only"],
            "Women's only",
        ),
    )


def trait_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Customer traits known before the emails, as numbers on a common scale."""
    x = pd.get_dummies(df[TRAITS], drop_first=True).astype(float)
    return (x - x.mean()) / x.std()

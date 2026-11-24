from pathlib import Path
import numpy as np
import pandas as pd


FEATURES = ["amount", "hour", "distance_km", "merchant_risk", "velocity_1h", "failed_attempts"]


def generate_transactions(n: int = 7000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    amount = np.clip(rng.lognormal(3.4, 1.0, n), 2, 25000)
    hour = rng.integers(0, 24, n)
    distance = np.clip(rng.gamma(1.7, 18, n), 0, 450)
    merchant = rng.beta(2.0, 5.0, n)
    velocity = rng.poisson(1.8, n)
    failed = rng.poisson(0.25, n)
    risk_score = (
        0.00010 * amount
        + 0.55 * ((hour <= 4) | (hour >= 23))
        + 0.012 * distance
        + 1.3 * merchant
        + 0.22 * velocity
        + 0.42 * failed
        + 0.75 * ((amount > 1200) & (distance > 80))
        + rng.normal(0, 0.35, n)
    )
    probability = 1 / (1 + np.exp(-(risk_score - 2.35)))
    fraud = rng.binomial(1, np.clip(probability, 0.01, 0.96))
    return pd.DataFrame({**{f: v for f, v in zip(FEATURES, [amount, hour, distance, merchant, velocity, failed])}, "fraud": fraud})


def ensure_data(path: str = "data/transactions.csv") -> pd.DataFrame:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        return pd.read_csv(p)
    df = generate_transactions()
    df.to_csv(p, index=False)
    return df

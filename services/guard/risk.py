import math
from statistics import median

import numpy as np
from sklearn.ensemble import IsolationForest

ALLOW_UP_TO = 30
VERIFY_UP_TO = 70
DEFAULT_TYPICAL_PAISE = 500000
RAPID_PAYMENT_COUNT = 3
UNCHECKED_ALERTS_POINTS = ALLOW_UP_TO + 5


def train_model():
    generator = np.random.default_rng(7)
    ratios = generator.lognormal(0, 0.5, 2000)
    recent = generator.choice([0, 1, 2], 2000, p=[0.8, 0.15, 0.05])
    samples = np.column_stack([np.log(ratios), recent])
    return IsolationForest(contamination=0.02, random_state=7).fit(samples)


MODEL = train_model()


def assess(
    amount_paise, past_amounts, new_device, new_payee, recent_count, reported_by_banks
):
    typical = median(past_amounts) if past_amounts else DEFAULT_TYPICAL_PAISE
    ratio = amount_paise / typical
    unusual = MODEL.predict([[math.log(ratio), recent_count]])[0] == -1
    unchecked = reported_by_banks is None
    reported = reported_by_banks or 0
    signals = [
        (reported > 0, 45 * reported, "receiver reported for fraud"),
        (unchecked, UNCHECKED_ALERTS_POINTS, "shared alerts could not be checked"),
        (new_device, 25, "new device"),
        (new_payee, 20, "new payee"),
        (ratio >= 5, 25, "amount far above usual"),
        (3 <= ratio < 5, 15, "amount above usual"),
        (recent_count >= RAPID_PAYMENT_COUNT, 25, "many payments in a short time"),
        (unusual and (ratio > 1 or recent_count > 1), 15, "unusual pattern"),
    ]
    matched = [(points, reason) for hit, points, reason in signals if hit]
    score = min(sum(points for points, _ in matched), 100)
    return score, [reason for _, reason in matched]

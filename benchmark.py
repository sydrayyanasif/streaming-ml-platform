"""Hold the warm-up fixed and compare online update intervals."""

import sys
import numpy as np
import pandas as pd
from experiment import load, valid, features, SGDRegressor


def benchmark():
    df = load(sys.argv[1] if len(sys.argv) > 1 else None)
    df = df[valid(df)]
    X, y = features(df), df.fare.to_numpy()
    rows = []
    for step in [0, 250, 1000, 4000]:
        model = SGDRegressor(
            loss="huber",
            epsilon=4,
            learning_rate="constant",
            eta0=0.003,
            random_state=42,
        )
        model.partial_fit(X[:1000], y[:1000])
        errors = []
        stride = step or len(y)
        for i in range(1000, len(y), stride):
            s = slice(i, i + stride)
            errors.extend(abs(y[s] - model.predict(X[s])))
            if step:
                model.partial_fit(X[s], y[s])
        rows.append(
            dict(
                policy=f"Every {step}" if step else "Frozen",
                trips=len(errors),
                MAE=np.mean(errors),
                P95=np.percentile(errors, 95),
                early_MAE=np.mean(errors[:4000]),
                late_MAE=np.mean(errors[-4000:]),
            )
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    result = benchmark()
    assert len(result) and not result.isna().any().any()
    result.to_csv("docs/benchmark.csv", index=False, float_format="%.6f", lineterminator="\n")
    print(result.to_string(index=False))

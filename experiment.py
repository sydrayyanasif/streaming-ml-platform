"""Replay completed trips in drop-off order, predicting before updating."""

import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import SGDRegressor

URL = "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet"


def load(path=None, n=50000):
    if path is None:
        from urllib.request import urlretrieve

        path = Path("runs/taxi.parquet")
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            urlretrieve(URL, path)
    df = (
        pd.read_parquet(
            path,
            columns=[
                "tpep_pickup_datetime",
                "tpep_dropoff_datetime",
                "trip_distance",
                "fare_amount",
                "passenger_count",
            ],
        )
        .iloc[:n]
        .copy()
    )
    df.columns = ["start", "end", "miles", "fare", "people"]
    df["minutes"] = (df.end - df.start).dt.total_seconds() / 60
    df["hour"] = df.start.dt.hour
    return df.sort_values("end")


def valid(df):
    return (
        df.miles.between(0.05, 100)
        & df.fare.between(0.1, 400)
        & df.people.between(1, 6)
        & df.minutes.between(0.5, 180)
        & df.hour.notna()
    )


def features(df):
    phase = df.hour.to_numpy() * np.pi / 12
    return np.column_stack(
        [df.miles / 5, df.minutes / 20, df.people / 3, np.sin(phase), np.cos(phase)]
    )


def replay(df, db, batch=1000):
    """Publish a complete run atomically. Preserve the prior snapshot on error."""
    if batch <= 0:
        raise ValueError("Batch must be positive")
    clean = df[valid(df)]
    if len(clean) <= batch:
        raise ValueError("Need more valid trips than one batch")
    if not clean.index.is_unique or not pd.api.types.is_integer_dtype(clean.index):
        raise ValueError("Trip IDs must be unique integers")
    db.execute("SAVEPOINT publish_replay")
    try:
        db.execute("DROP TABLE IF EXISTS events")
        result = _write_run(clean, db, batch)
    except BaseException:
        db.execute("ROLLBACK TO publish_replay")
        raise
    finally:
        db.execute("RELEASE publish_replay")
    return result


def _write_run(clean, db, batch):
    db.execute(
        "CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, batch INTEGER, fare REAL, prediction REAL, version INTEGER)"
    )
    model = SGDRegressor(
        loss="huber", epsilon=4, learning_rate="constant", eta0=0.003, random_state=42
    )
    results = []
    for v, start in enumerate(range(0, len(clean), batch)):
        block = clean.iloc[start : start + batch]
        X, y = features(block), block.fare.to_numpy()
        if v == 0:
            reference = block.miles.mean()
            sigma = max(block.miles.std(ddof=0), 1e-8)
            baseline = np.median(y)
        else:
            pred = model.predict(X)
            drift = abs(block.miles.mean() - reference) / sigma
            db.executemany(
                "INSERT INTO events VALUES(?,?,?,?,?)",
                [
                    (int(i), v, float(t), float(p), v)
                    for i, t, p in zip(block.index, y, pred)
                ],
            )
            results.append(
                dict(
                    batch=v,
                    count=len(y),
                    MAE=np.abs(y - pred).mean(),
                    median_MAE=np.abs(y - baseline).mean(),
                    drift=drift,
                )
            )
        model.partial_fit(X, y)
    if not results:
        raise ValueError("Need more valid trips than one batch")
    return pd.DataFrame(results)


def run(path=None):
    df = load(path)
    Path("runs").mkdir(exist_ok=True)
    with sqlite3.connect("runs/replay.sqlite") as db:
        out = replay(df, db)
    out.to_csv("scores.csv", index=False)
    print(
        len(df),
        valid(df).sum(),
        np.average(out[["MAE", "median_MAE"]], weights=out["count"], axis=0),
    )
    fig, axes = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    out.plot(
        x="batch",
        y=["MAE", "median_MAE"],
        ax=axes[0],
        ylabel="Absolute error ($)",
        color=["#007d74", "#e7833d"],
    )
    out.plot(
        x="batch", y="drift", ax=axes[1], ylabel="Distance shift (σ)", color="#4855af"
    )
    fig.tight_layout()
    fig.savefig("comparison.png")


if __name__ == "__main__":
    import sys

    run(*sys.argv[1:])

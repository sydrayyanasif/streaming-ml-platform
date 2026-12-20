# Taxi fare replay

[**Open live demo**](https://sydrayyanasif.github.io/streaming-ml-platform/) · [Watch the walkthrough](https://sydrayyanasif.github.io/media/streaming-ml-platform.mp4)

Pause the replay or drag the timeline to inspect one batch. Filter the log to show alerts and download the results as CSV. The replay uses recorded predictions from historical trips.

![Fare error and distance drift during a taxi trip replay](docs/preview.png)

Can an online model estimate a completed trip’s metered fare before the fare arrives?

The online model averaged **$1.76 MAE** against **$12.58** for the fixed median. Of 50,000 source rows, 47,543 passed quality checks. The first 1,000 valid trips initialise both models. The remaining 46,543 are scored before each update.

![Experiment comparison](comparison.png)

## Explore the results

Use Python 3.13 in a fresh virtual environment. Run these commands in the repository root. The dashboard starts from the included scores and needs no training run.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Design

```mermaid
flowchart LR
  NYC taxi parquet --> Validation --> Batches --> Prediction --> SQLite --> Monitoring
```

The [online SGD regressor](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.SGDRegressor.html) uses Huber loss, mileage, elapsed minutes, passenger count and cyclic time features. Each batch gets a model version. Inspect runs/replay.sqlite for actual fares, predictions and errors by version. The dashboard lets you replay the history and adjust the distance-shift alert.

## Data and reproduction

[NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · January 2024 yellow taxis. The script downloads the monthly Parquet file and sorts the first 50,000 rows by drop-off. Pass a local Parquet path as the first positional argument to reuse a download. Invalid distances, fares, durations, hours and passenger counts are excluded.

```bash
python -m unittest -v
python experiment.py
```

The experiment replaces scores.csv and comparison.png. The dashboard reads scores.csv when it starts.

## Interpretation

Trip duration and distance are known at completion. Using these numbers to advertise a pickup-time forecast would leak future data. This single-machine replay measures a small time slice. A live transport, durable checkpoints and evaluation on later months would be needed for a deployment.

## Run with Docker

```bash
docker build -t streaming-ml-platform .
docker run --rm -p 127.0.0.1:8501:8501 streaming-ml-platform
```

Open [the local dashboard](http://localhost:8501). The included workflow runs unit tests on pushes and pull requests.

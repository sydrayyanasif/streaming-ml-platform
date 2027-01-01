# Taxi fare replay

[**Open live demo**](https://sydrayyanasif.github.io/streaming-ml-platform/) · [**Benchmark results**](https://sydrayyanasif.github.io/streaming-ml-platform/benchmark.html) · [Watch the walkthrough](https://sydrayyanasif.github.io/media/streaming-ml-platform.mp4)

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

## Reproduce the benchmark

### How often should the model update?

Updating every 250 trips cut mean absolute error from $2.04 to $1.71 compared with updating every 4,000 trips.

```mermaid
flowchart TD
A["Taxi parquet"] --> B["Filter and sort"] --> C["Fit first 1,000"]
C --> D["Predict next block"] --> E["Score errors"] --> F["Update SGD"]
F -->|Next block| D
```

Each policy starts with the same 1,000 trips from the January 2024 NYC yellow taxi sample. Predict each block before fitting on it. All four policies face the same 46,543 completed trips in drop-off order. Frozen uses the initial fit throughout.

The first 4,000 predictions explain much of the gap. The slower policy still uses its initial fit for that entire block. In the final 4,000 predictions it narrowly beats the faster policy. The experiment measures one historical sample and excludes update cost.

Install the project requirements first, then run the following from the repository root.

```bash
python benchmark.py
```

The default run downloads the January 2024 parquet. Pass a local file path as the first argument to reuse a copy. The run writes [benchmark.csv](docs/benchmark.csv). The web report shows the published reference run.

[Data source · NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Interactive report](https://sydrayyanasif.github.io/streaming-ml-platform/benchmark.html) · [Browser checks](https://github.com/sydrayyanasif/streaming-ml-platform/actions/workflows/browser.yml)

The browser workflow uses Playwright to exercise the demo, review mobile widths, change report metrics and download the results. To run locally, install Node.js 22 and run `npm install --no-save --package-lock=false playwright@1.56.1`, `npx playwright install chromium` and `node browser.cjs`.

## Licensing and attribution

Copyright © 2026 Syed Rayyan Ali. No open-source license has been granted for the original code. Third-party materials retain their respective terms.

The trip records come from the [NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). The repository publishes aggregate errors. The original parquet is downloaded separately.

After a benchmark rerun, use `python test_report.py` to refresh the chart and review the written conclusions. The unit suite checks the displayed values against the CSV.

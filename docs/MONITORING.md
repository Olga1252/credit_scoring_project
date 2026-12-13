# Credit Scoring Monitoring

## Overview

The monitoring stack covers two complementary areas:

- Service observability with Prometheus and Grafana.
- ML data drift monitoring with Evidently.

## Architecture

```text
Client
  |
  v
Frontend (Nginx)
  |
  v
FastAPI + ONNX Runtime
  |
  +---- /metrics ----> Prometheus ----> Grafana
  |
  +---- input data ---> Evidently ----> HTML and JSON reports
```

## Prometheus metrics

The FastAPI application exposes metrics at `/metrics`.

Available project metrics:

- `credit_scoring_http_requests_total`
- `credit_scoring_http_request_duration_seconds`
- `credit_scoring_predictions_total`
- `credit_scoring_default_probability`
- `credit_scoring_model_ready`

## Alert rules

Prometheus evaluates alerts for:

- API unavailability.
- Model readiness failure.
- HTTP 5xx error rate above 5 percent.
- p95 response latency above one second.

## Local monitoring stack

Start the complete stack from the project root:

```powershell
docker compose -f docker-compose.monitoring.yml up -d --build
```

Open the services:

- Frontend: http://127.0.0.1:8080
- Prometheus: http://127.0.0.1:9090
- Grafana: http://127.0.0.1:3000

Grafana local credentials:

```text
username: admin
password: admin
```

The provisioned dashboard is available under:

```text
Dashboards -> MLOps -> Credit Scoring MLOps
```

Stop the stack:

```powershell
docker compose -f docker-compose.monitoring.yml down
```

Named Docker volumes preserve Prometheus and Grafana data.

## Data drift monitoring

Evidently runs in a separate Python environment because the serving API
uses Pandas 3, while the pinned Evidently version requires Pandas 2.

Create and install the monitoring environment:

```powershell
py -3.12 -m venv .venv-monitoring
.\.venv-monitoring\Scripts\python.exe -m pip install -r requirements-monitoring.txt
```

Generate a report from the real train and test datasets:

```powershell
.\.venv-monitoring\Scripts\python.exe -m src.monitoring.generate_drift_report
```

Generate a demonstration report with artificial drift:

```powershell
.\.venv-monitoring\Scripts\python.exe -m src.monitoring.generate_drift_report --simulate-drift --output-dir reports/monitoring/simulated
```

Generated reports are written to `reports/monitoring/` and excluded from Git.

## Verified results

The local verification confirmed:

- The model readiness metric returned `1`.
- Prometheus successfully scraped the FastAPI backend.
- Grafana displayed model readiness, prediction count, request rate,
  prediction rate, and p95 latency.
- Twenty test predictions were collected by Prometheus and displayed
  in Grafana.
- Evidently detected artificial drift in 8 of 23 features.
- The drift share was `0.348`, above the configured `0.3` threshold.
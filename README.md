# FastAPI Monitoring Stack with Grafana, Prometheus, Loki & Promtail

A production-style observability demo built using **FastAPI**, **Prometheus**, **Grafana**, **Loki**, and **Promtail** for monitoring APIs, collecting logs, visualizing metrics, and simulating realistic traffic patterns.

This project demonstrates:

* **Application monitoring** using Prometheus metrics
* **Centralized logging** using Loki
* **Log shipping** using Promtail
* **Dashboards & visualization** using Grafana
* **Traffic simulation** for testing monitoring dashboards
* **Containerized setup** using Docker Compose
* **Experimental Grafana Alloy configuration** (present but intentionally disabled/commented)

---

# Table of Contents

* [Architecture Overview](#architecture-overview)
* [Tech Stack](#tech-stack)
* [Project Structure](#project-structure)
* [How the Monitoring Flow Works](#how-the-monitoring-flow-works)
* [Prerequisites](#prerequisites)
* [Setup Instructions](#setup-instructions)
* [Running Traffic Simulation](#running-traffic-simulation)
* [FastAPI Endpoints](#fastapi-endpoints)
* [Prometheus Monitoring](#prometheus-monitoring)
* [Loki Logging](#loki-logging)
* [Promtail Log Collection](#promtail-log-collection)
* [Grafana Dashboard Setup](#grafana-dashboard-setup)
* [Grafana Dashboard Metrics Explained](#grafana-dashboard-metrics-explained)
* [Troubleshooting](#troubleshooting)

---

# Architecture Overview

The observability pipeline looks like this:

```text
                     ┌────────────────────┐
                     │ Traffic Generator  │
                     │ (traffic-generator)│
                     └─────────┬──────────┘
                               │
                               ▼
                     ┌───────────────────┐
                     │     FastAPI App   │
                     │   Metrics + Logs  │
                     └───────┬─────┬─────┘
                             │     │
               Metrics       │     │ Logs
                             │     │
                             ▼     ▼
                   ┌────────────┐ ┌────────────┐
                   │Prometheus  │ │ Promtail   │
                   │(scraping)  │ │log shipping│
                   └──────┬─────┘ └─────┬──────┘
                          │             │
                          │             │
                          │             ▼
                          │          ┌──────┐
                          │          │ Loki │
                          │          └──────┘
                          │             │
                          ▼             ▼
                    ┌────────────────────────┐
                    │        Grafana         │
                    │ Dashboards + Explore   │
                    └───────────────────────┘
                              
```

---

# Tech Stack

| Component      | Purpose                         |
| -------------- | ------------------------------- |
| FastAPI        | API server                      |
| Prometheus     | Metrics scraping and monitoring |
| Grafana        | Visualization and dashboards    |
| Loki           | Log aggregation system          |
| Promtail       | Log collector for Loki          |
| Docker Compose | Multi-container orchestration   |
| httpx          | Traffic generation              |
| psutil         | CPU and memory metrics          |

---

# Project Structure

```text
grafana-demo-main/
│
├── app/
│   ├── main.py
│   └── requirements.txt
│
├── prometheus/
│   └── prometheus.yml
│
├── loki/
│   └── loki-config.yml
│
├── promtail/
│   └── promtail-config.yml
│
├── alloy/
│   └── config.alloy
│
├── dashboard-1780314474720.json
├── docker-compose.yaml
├── Dockerfile
├── traffic-generator.py
├── pyproject.toml
└── README.md
```

---

# File-by-File Explanation

## `app/main.py`

This is the core FastAPI application.

Responsibilities:

* Defines REST API endpoints
* Exposes Prometheus metrics
* Collects request telemetry
* Emits logs for Loki ingestion
* Simulates realistic latency and failures

### Features

#### Request Metrics

The app tracks:

* Total requests
* Request duration (latency)
* Request size
* Response size
* Error count
* In-flight requests
* CPU usage
* Memory usage

Examples of exposed metrics:

```text
http_requests_total
http_request_duration_seconds
http_requests_in_progress
http_request_size_bytes
http_response_size_bytes
http_errors_total
system_cpu_usage_percent
system_memory_usage_percent
```

---

#### Logging Middleware

The app logs every request using Python logging.

Each log contains:

```text
timestamp
log level
request id
http method
path
status code
message
```

Example:

```text
2026-06-01 11:30:20
level=INFO
request_id=123
method=GET
path=/users
status=200
message=request_completed
```

These logs are collected by **Promtail** and stored in **Loki**.

---

#### Background Metrics Collector

A background thread continuously tracks:

```python
psutil.cpu_percent()
psutil.virtual_memory().percent
```

This creates real-time CPU and memory dashboards in Grafana.

---

## `traffic-generator.py`

This file simulates realistic user traffic.

It continuously sends requests to the FastAPI service and intentionally generates:

* Successful requests
* Slow responses
* CPU-heavy requests
* Random failures
* 404 errors
* POST requests

### Why this file matters

Without traffic:

* Grafana graphs remain mostly empty
* Prometheus has little data
* Loki receives very few logs

This script makes the monitoring stack look like a production system.

### Simulated Behavior

#### Continuous Traffic

Runs multiple async workers:

```python
worker()
```

Workers repeatedly hit endpoints with random delays.

---

#### Burst Traffic

The script periodically creates sudden traffic spikes:

```python
burst_traffic()
```

This helps visualize:

* Request spikes
* Increased latency
* Error rates
* CPU spikes

These bursts are useful when testing dashboards.

---

## `Dockerfile`

Builds the FastAPI application container.

Steps:

1. Uses Python 3.12 slim image
2. Copies dependencies
3. Installs requirements
4. Copies app source
5. Starts Uvicorn

Application runs on:

```text
PORT 8000
```

---

## `docker-compose.yaml`

This is the orchestration layer.

It starts:

```text
app
prometheus
grafana
loki
promtail
```

All services communicate using Docker networking.

---

## `prometheus/prometheus.yml`

Configures Prometheus scraping.

Current scrape interval:

```yaml
scrape_interval: 5s
```

Prometheus scrapes:

```yaml
app:8000
```

Meaning:

```text
FastAPI /metrics endpoint
```

every 5 seconds.

---

## `loki/loki-config.yml`

Defines Loki storage and indexing.

This project uses:

```text
filesystem storage
TSDB index
schema v13
```

Loki stores logs locally in:

```text
/tmp/loki
```

---

## `promtail/promtail-config.yml`

Promtail collects Docker logs and pushes them into Loki.

It reads logs from:

```text
/var/lib/docker/containers
```

Then forwards them to:

```text
http://loki:3100/loki/api/v1/push
```

Promtail acts as:

```text
Docker logs → Loki bridge
```

---

## `alloy/config.alloy`

Contains a **Grafana Alloy** configuration.

Currently:

```text
NOT ACTIVE
```

because the service is commented out in `docker-compose.yaml`.

Alloy is a newer observability agent from Grafana Labs that can replace tools like:

* Promtail
* Grafana Agent

In this project it is included for experimentation but not enabled.

---

## `dashboard-1780314474720.json`

Exported Grafana dashboard.

This contains panels for monitoring metrics such as:

* Requests per second
* Latency
* Errors
* Throughput
* Resource usage

You can import this dashboard directly into Grafana.

---

# How the Monitoring Flow Works

## Step 1 — FastAPI emits metrics

FastAPI exposes metrics at:

```text
http://localhost:8000/metrics
```

Prometheus format example:

```text
http_requests_total
http_request_duration_seconds
```

---

## Step 2 — Prometheus scrapes metrics

Prometheus periodically fetches:

```text
/metrics
```

from FastAPI.

It stores time-series data.

Examples:

```text
CPU usage over time
request latency
request rate
error count
```

---

## Step 3 — FastAPI emits logs

Request middleware generates logs.

Example:

```text
GET /users 200
POST /users 201
GET /users/999 404
```

---

## Step 4 — Promtail collects logs

Promtail tails Docker container logs.

Then pushes them to Loki.

---

## Step 5 — Loki stores logs

Loki indexes logs using labels.

This allows querying logs efficiently inside Grafana.

---

## Step 6 — Grafana visualizes everything

Grafana connects to:

* Prometheus → metrics
* Loki → logs

You can build dashboards and investigate failures.

---

# Prerequisites

Install:

* Docker
* Docker Compose
* Python 3.11+

Verify installation:

```bash
docker --version
docker compose version
python --version
```

---

# Setup Instructions

## 1. Clone Repository

```bash
git clone <repo-url>
cd grafana-demo-main
```

---

## 2. Start Containers

Run:

```bash
docker compose up --build
```

Containers started:

```text
fastapi_app
prometheus
grafana
loki
promtail
```

---

## 3. Verify Services

### FastAPI

```text
http://localhost:8000
```

Metrics:

```text
http://localhost:8000/metrics
```

---

### Prometheus

```text
http://localhost:9090
```

Check:

```text
Status → Targets
```

Target should be:

```text
UP
```

---

### Grafana

```text
http://localhost:3000
```

Default login:

```text
username: admin
password: admin
```

---

### Loki

Runs internally:

```text
http://localhost:3100
```

---

# Running Traffic Simulation

Install dependency:

```bash
pip install httpx
```

Run:

```bash
python traffic-generator.py
```

This will continuously generate requests.

Expected outcomes:

* Metrics increase
* CPU spikes
* Request bursts
* Random failures
* More Loki logs
* Active Grafana panels

---

# FastAPI Endpoints

| Endpoint         | Method | Purpose                  |
| ---------------- | -----: | ------------------------ |
| `/`              |    GET | Service root             |
| `/health`        |    GET | Health check             |
| `/users`         |    GET | Fetch users              |
| `/users/{id}`    |    GET | Fetch user               |
| `/users`         |   POST | Create user              |
| `/slow`          |    GET | Slow endpoint simulation |
| `/cpu-intensive` |    GET | CPU stress simulation    |
| `/random-error`  |    GET | Random 500 failures      |
| `/metrics`       |    GET | Prometheus metrics       |

---

# Prometheus Monitoring

Prometheus is responsible for **collecting metrics**.

Think of Prometheus as:

```text
metrics database + scraper
```

Instead of pushing metrics to Prometheus, the application exposes:

```text
/metrics
```

Prometheus then pulls data.

Example query:

```promql
rate(http_requests_total[1m])
```

Meaning:

```text
requests per second in the last minute
```

Useful PromQL queries:

### Request Rate

```promql
sum(rate(http_requests_total[1m]))
```

### Error Rate

```promql
sum(rate(http_errors_total[1m]))
```

### CPU Usage

```promql
system_cpu_usage_percent
```

### Memory Usage

```promql
system_memory_usage_percent
```

### Latency

```promql
histogram_quantile(
  0.95,
  rate(http_request_duration_seconds_bucket[5m])
)
```

---

# Loki Logging

Loki is Grafana’s log aggregation system.

Think of Loki as:

```text
Prometheus for logs
```

Instead of storing numeric metrics, Loki stores:

```text
application logs
container logs
structured log streams
```

You can search logs inside Grafana.

Example LogQL query:

```logql
{job="fastapi"}
```

Filter errors:

```logql
{job="fastapi"} |= "500"
```

Find request failures:

```logql
{job="fastapi"} |= "request_failed"
```

---

# Promtail Log Collection

Promtail is responsible for:

```text
Read logs → Attach labels → Push to Loki
```

Flow:

```text
Docker logs
    ↓
Promtail
    ↓
Loki
    ↓
Grafana Explore
```

Promtail scrapes:

```text
/var/lib/docker/containers
```

This allows it to collect logs emitted by Docker containers.

---

# Grafana Dashboard Setup

## Step 1 — Open Grafana

```text
http://localhost:3000
```

Login:

```text
admin/admin
```

---

## Step 2 — Add Prometheus Data Source

Navigate:

```text
Connections → Data Sources → Add data source
```

Choose:

```text
Prometheus
```

URL:

```text
http://prometheus:9090
```

Click:

```text
Save & Test
```

---

## Step 3 — Add Loki Data Source

Add another source.

Choose:

```text
Loki
```

URL:

```text
http://loki:3100
```

Click:

```text
Save & Test
```

---

## Step 4 — Import Dashboard

Navigate:

```text
Dashboards → Import
```

Upload:

```text
dashboard-1780314474720.json
```

Choose your Prometheus datasource.

Click:

```text
Import
```

---

## Step 5 — Start Traffic

Run:

```bash
python traffic-generator.py
```

Now the dashboard should become active.

---
![Project Dashboard](./dashboard-example/dashboard01.png)
# Grafana Dashboard Metrics Explained

## Requests Per Second (RPS)

Measures:

```text
How many requests the API receives per second
```

Useful for:

* Load spikes
* Traffic analysis

---

## Latency

Measures:

```text
How long requests take
```

Useful for:

* Slow endpoints
* Performance bottlenecks

---

## Error Rate

Tracks:

```text
4xx and 5xx responses
```

Useful for:

* Failed APIs
* System instability

---

## CPU Usage

Shows:

```text
Current CPU utilization
```

Useful for:

```text
Capacity planning
performance debugging
```

---

## Memory Usage

Tracks RAM usage over time.

Useful for:

```text
memory leaks
resource pressure
```

---

# Grafana Alloy (Commented Configuration)

This repository includes:

```text
alloy/config.alloy
```

but Alloy is disabled in:

```yaml
docker-compose.yaml
```

The service is intentionally commented out.

Alloy configuration currently:

* Discovers Docker containers
* Reads Docker logs
* Pushes logs to Loki

Conceptually:

```text
Docker Logs
      ↓
    Alloy
      ↓
     Loki
```

If enabled, Alloy can replace Promtail for log collection.

Current project state:

```text
Promtail = active
Alloy = present but disabled
```

---

# Troubleshooting

## Prometheus target is DOWN

Check:

```bash
docker ps
```

Verify app container is running.

Then inspect:

```bash
docker logs prometheus
```

---

## Grafana dashboard empty

Most common reason:

```text
No traffic
```

Run:

```bash
python traffic-generator.py
```

---

## No logs in Grafana

Check Promtail:

```bash
docker logs promtail
```

Check Loki:

```bash
docker logs loki
```

Try query:

```logql
{job="fastapi"}
```

---

## Metrics not appearing

Verify:

```text
http://localhost:8000/metrics
```

should return Prometheus metrics.

---

# Future Improvements

Possible enhancements:

* Alerting rules
* Grafana provisioning
* Persistent volumes
* Authentication
* OpenTelemetry integration
* Kubernetes deployment
* Auto-import dashboards
* Replace Promtail with Alloy
* Distributed tracing

---

# License

For educational and demonstration purposes.

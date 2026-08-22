# Industrial Fleet Data Platform

This repository contains the Data Engineering portion of the larger Industrial Fleet Intelligence
Platform.

Authoritative full monorepo:
[industrial-fleet-intelligence](https://github.com/JoaoTravalini/industrial-fleet-intelligence)

This focused repository exists to make domain-specific review easier. It isolates the local
event-driven data pipeline:

```text
Telemetry Simulator -> Apache Kafka -> Spark Structured Streaming -> Bronze -> Silver -> Gold
```

It is not a runtime microservice split. The full monorepo remains the complete implementation.

## Start Here

If you have 5 minutes:

1. Read the focused architecture: [docs/architecture.md](docs/architecture.md)
2. Open the walkthrough notebook: [notebooks/01_streaming_pipeline_walkthrough.ipynb](notebooks/01_streaming_pipeline_walkthrough.ipynb)
3. Inspect Bronze ingestion: [pipelines/streaming/bronze_ingestion.py](pipelines/streaming/bronze_ingestion.py)
4. Inspect Silver validation: [pipelines/streaming/silver_transformation.py](pipelines/streaming/silver_transformation.py)
5. Inspect Gold analytics: [pipelines/batch/gold_transformation.py](pipelines/batch/gold_transformation.py)
6. Review key tests:
   [tests/test_telemetry_simulator.py](tests/test_telemetry_simulator.py),
   [tests/test_kafka_streaming.py](tests/test_kafka_streaming.py),
   [tests/test_spark_bronze.py](tests/test_spark_bronze.py),
   [tests/test_spark_silver.py](tests/test_spark_silver.py),
   [tests/test_spark_gold.py](tests/test_spark_gold.py)

## Architecture

```mermaid
flowchart LR
    Simulator[Telemetry Simulator] --> Kafka[Apache Kafka]
    Kafka --> Spark[Spark Structured Streaming]
    Spark --> Bronze[Bronze Parquet]
    Bronze --> Silver[Silver Parquet]
    Silver --> Gold[Gold Parquet]
```

## What This Repository Demonstrates

- deterministic synthetic telemetry generation
- event-driven Kafka ingestion
- Kafka metadata preservation
- deterministic business event identity
- raw Bronze lineage and payload hashing
- Silver schema validation, typing, deduplication, duplicate audit, and quarantine
- Gold descriptive machine, one-minute window, and fleet aggregations
- Parquet storage
- Spark Structured Streaming checkpoints
- Docker-based local Kafka and Spark infrastructure
- unit tests that do not require live Kafka or Spark

## Telemetry Contract

The telemetry contract is tracked in
[services/simulator/telemetry_contract.json](services/simulator/telemetry_contract.json). Events
contain:

- `schema_version`
- `event_id`
- `machine_code`
- `sequence_number`
- `event_time`
- `source`
- `product_quality_type`
- `air_temperature_k`
- `process_temperature_k`
- `rotational_speed_rpm`
- `torque_nm`
- `tool_wear_min`
- `vibration_mm_s`
- `pressure_bar`

`event_id` is a deterministic UUID5 derived from schema version, machine code, sequence number,
and event time. The committed fixture is
[data/sample/telemetry_events.jsonl](data/sample/telemetry_events.jsonl).

## Kafka Ingestion

Kafka uses topic `industrial.telemetry.v1` with three partitions and local replication factor `1`.
Messages are UTF-8 JSON and are keyed by `machine_code`.

Kafka source coordinates are `(topic, partition, offset)`. They are distinct from business event
identity (`event_id`) and payload identity (`payload_sha256`).

## Bronze Layer

Bronze preserves every Kafka record as raw lineage:

- `kafka_topic`
- `kafka_partition`
- `kafka_offset`
- `kafka_timestamp`
- `kafka_key`
- `raw_value`
- `bronze_ingested_at`
- `payload_sha256`

Bronze does not deduplicate business events. Duplicate `event_id` values at different Kafka
offsets are valid raw records.

## Silver Layer

Silver parses Bronze `raw_value`, validates the telemetry contract, casts canonical types, and
separates records into:

- canonical valid telemetry: `data/silver/telemetry/`
- valid duplicate audit records: `data/silver/duplicates/`
- invalid quarantine records: `data/silver/quarantine/`

Canonical Silver keeps one valid record per `event_id`. Invalid records retain raw payload and
Kafka lineage with stable rejection reasons.

## Gold Layer

Gold reads canonical Silver and writes descriptive analytics:

- machine summary: `data/gold/machine_summary/`
- one-minute machine windows: `data/gold/machine_windows/`
- fleet summary: `data/gold/fleet_summary/`

Gold intentionally contains no failure predictions, anomaly scores, risk scores, health scores,
SHAP values, or model outputs.

## Why Parquet

Parquet is the implemented storage format because it is open, local-friendly, columnar,
Spark-native, and easy to inspect without requiring a table-service dependency. In this repository,
Parquet is sufficient for demonstrating raw lineage, typed curation, analytical aggregation,
checkpointed streaming ingestion, and reproducible local validation.

## Quick Start

Create and install the focused local environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Validate the Python-only surface:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check --no-cache .
.\.venv\Scripts\python.exe -m ruff format --check --no-cache .
```

Run inexpensive local configuration checks:

```powershell
.\.venv\Scripts\python.exe scripts/check_telemetry_simulator.py
.\.venv\Scripts\python.exe scripts/check_environment.py
docker compose config
```

## Run The Pipeline

Start Kafka and Spark:

```powershell
docker compose up -d kafka spark
```

Create or verify the Kafka topic:

```powershell
.\.venv\Scripts\python.exe scripts/setup_kafka.py
```

Produce deterministic telemetry:

```powershell
.\.venv\Scripts\python.exe scripts/produce_telemetry_kafka.py
```

Run Bronze, Silver, and Gold:

```powershell
.\.venv\Scripts\python.exe scripts/run_spark_bronze_docker.py
.\.venv\Scripts\python.exe scripts/run_spark_silver_docker.py
.\.venv\Scripts\python.exe scripts/run_spark_gold_docker.py
```

Run Docker-backed validators when services are running:

```powershell
.\.venv\Scripts\python.exe scripts/check_kafka.py
.\.venv\Scripts\python.exe scripts/check_spark_bronze.py
.\.venv\Scripts\python.exe scripts/check_spark_silver.py
.\.venv\Scripts\python.exe scripts/check_spark_gold.py
```

## Validation

CI runs:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check --no-cache .
.\.venv\Scripts\python.exe -m ruff format --check --no-cache .
```

Normal tests are pure Python and do not require Docker, Kafka, or Spark. Spark code imports PySpark
lazily inside functions executed in the Spark container.

## Repository Structure

```text
industrial-fleet-data-platform/
|-- .github/workflows/ci.yml
|-- data/sample/telemetry_events.jsonl
|-- docs/
|-- notebooks/01_streaming_pipeline_walkthrough.ipynb
|-- pipelines/streaming/
|-- pipelines/batch/
|-- reports/telemetry/
|-- reports/streaming/
|-- scripts/
|-- services/simulator/
|-- services/streaming/
|-- tests/
|-- .env.example
|-- .gitignore
|-- AGENTS.md
|-- docker-compose.yml
|-- pyproject.toml
`-- README.md
```

## Engineering Decisions

- Bronze preserves source records and Kafka metadata.
- Silver owns business validation and deterministic `event_id` deduplication.
- Gold remains descriptive analytics over canonical Silver.
- Runtime data and checkpoints are ignored by Git.
- Spark is container-based; host PySpark is intentionally not a dependency.
- Kafka and Spark ports are local-development scoped.

## Limitations

- All telemetry is deterministic synthetic data.
- The pipeline is local-development infrastructure, not a production orchestrator.
- Bronze/Silver/Gold are local Parquet datasets, not managed lakehouse tables.
- Live Kafka and Spark validators require Docker services to be running.
- This repo deliberately excludes API, frontend, PostgreSQL, ML, anomaly, drift, SHAP, MLflow, and copilot code.

## Possible Evolution: Delta Lake

Delta Lake would be a reasonable future extension for transaction logs, ACID semantics, schema
evolution/enforcement, MERGE/upsert patterns, and time travel. It is intentionally outside the
current implementation so this repository stays focused on the existing Parquet-based design.

## Relationship To The Full Platform

The full Industrial Fleet Intelligence Platform monorepo contains the complete portfolio system,
including areas intentionally excluded here. This repository is the focused Data Engineering
review surface derived from that project, not a replacement for it.

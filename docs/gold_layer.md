# Gold Layer

Gold is the descriptive analytics layer over canonical Silver telemetry. It is implemented in
`pipelines/batch/gold_transformation.py`.

## Scope

Gold remains descriptive analytics. It does not introduce:

- failure predictions
- anomaly scores
- health scores
- risk scores
- SHAP values
- maintenance recommendations
- model outputs

Those concepts are outside this focused Data Platform repository.

## Input And Outputs

Gold reads only canonical Silver:

```text
data/silver/telemetry/
```

Gold writes exactly three Parquet datasets:

- `data/gold/machine_summary/`
- `data/gold/machine_windows/`
- `data/gold/fleet_summary/`

Generated Gold data is ignored by Git.

## Machine Summary

`machine_summary` has one row per `machine_code`. It includes:

- `event_count`
- `distinct_event_count`
- first and latest event time
- deterministic latest telemetry observation fields
- `latest_product_quality_type`
- min, average, and max sensor aggregates
- event counts by product-quality type

The latest row is selected deterministically by event time and Kafka lineage:

1. `event_time` descending
2. `source_kafka_timestamp` descending
3. `source_kafka_topic` descending
4. `source_kafka_partition` descending
5. `source_kafka_offset` descending
6. `event_id` descending

## Machine Windows

`machine_windows` uses fixed one-minute event-time tumbling windows. The grain is:

```text
machine_code + window_start + window_end
```

Windows are not split by `product_quality_type`. Each row includes event counts by product-quality
type and min/avg/max sensor aggregates for that machine/window.

## Fleet Summary

`fleet_summary` contains one row:

```text
fleet_scope = "all_machines"
```

It includes fleet machine count, event count, first/latest event time, product-quality event
counts, and min/avg/max sensor aggregates.

## Product Quality Semantics

`product_quality_type` is an event-level synthetic attribute. It is not a stable machine class.
The same `machine_code` can validly have different product-quality values over time. Gold counts
event distributions and selects the latest observed value; it does not classify a machine as an
`H`, `L`, or `M` machine.

## Accounting Invariants

Gold validates:

```text
Silver rows = sum(machine_summary.event_count)
Silver rows = sum(machine_windows.event_count)
Silver rows = fleet_summary.event_count
distinct Silver machines = machine_summary rows
distinct Silver machines = fleet_summary.machine_count
product-quality counts reconcile with event counts
```

## Commands

Run the snapshot rebuild:

```powershell
.\.venv\Scripts\python.exe scripts/run_spark_gold_docker.py
```

Run the Docker-backed Gold validator:

```powershell
.\.venv\Scripts\python.exe scripts/check_spark_gold.py
```

The static representative Gold policy summary is tracked at
`reports/streaming/spark_gold_summary.json`.

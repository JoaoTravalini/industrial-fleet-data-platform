# Architecture

This repository isolates the Data Engineering path from the larger Industrial Fleet Intelligence Platform:

```mermaid
flowchart LR
    Simulator[Telemetry Simulator] --> Kafka[Apache Kafka]
    Kafka --> SparkBronze[Spark Structured Streaming]
    SparkBronze --> Bronze[Bronze Parquet]
    Bronze --> Silver[Silver Parquet]
    Silver --> Gold[Gold Parquet]
```

The complete monorepo remains the authoritative full implementation:
[industrial-fleet-intelligence](https://github.com/JoaoTravalini/industrial-fleet-intelligence).
This focused repository exists so a technical reviewer can inspect the streaming data-platform
contract without also navigating API, dashboard, database, and ML areas.

## Implemented Data Flow

1. `services/simulator/telemetry.py` generates deterministic synthetic telemetry events.
2. `services/streaming/kafka.py` serializes those events as UTF-8 JSON and uses `machine_code` as the Kafka message key.
3. Kafka runs locally as a single-node KRaft broker using `apache/kafka:4.3.1`.
4. Spark runs in Docker using `apache/spark:4.0.4-scala2.13-java17-python3-ubuntu`.
5. `pipelines/streaming/bronze_ingestion.py` reads Kafka through Spark Structured Streaming and writes raw Bronze Parquet.
6. `pipelines/streaming/silver_transformation.py` parses, validates, deduplicates, audits duplicates, and quarantines invalid raw records.
7. `pipelines/batch/gold_transformation.py` builds descriptive machine, one-minute window, and fleet aggregates from canonical Silver telemetry.

## Kafka Boundary

Kafka is the event-ingestion boundary. Producers write to the topic `industrial.telemetry.v1`
with three partitions and replication factor `1` for local development. The message key is the
UTF-8 `machine_code`, which keeps records for a machine consistently partitioned by Kafka's key
partitioning policy.

The Kafka record coordinate is:

```text
topic + partition + offset
```

Those source coordinates are not the same as business event identity. They describe where Kafka
stored a record. The business event identity is `event_id`, and the raw payload identity is
`payload_sha256`.

## Bronze Contract

Bronze is source-faithful. It writes the Kafka record shape to Parquet without parsing or
deduplicating business events. The required Bronze columns are:

- `kafka_topic`
- `kafka_partition`
- `kafka_offset`
- `kafka_timestamp`
- `kafka_key`
- `raw_value`
- `bronze_ingested_at`
- `payload_sha256`

Bronze records are generated at `data/bronze/telemetry/`. Spark checkpoint state is generated at
`data/checkpoints/spark/bronze_telemetry/`. Both are ignored by Git.

## Silver Contract

Silver is the validated canonical business-event layer. It reads Bronze Parquet and writes:

- `data/silver/telemetry/`: one canonical valid record per `event_id`
- `data/silver/duplicates/`: valid non-canonical records with repeated `event_id`
- `data/silver/quarantine/`: invalid records with raw payload, Kafka lineage, and rejection reasons

Silver validates exact event fields, strict scalar typing, UUID shape, timestamp format,
machine-code range, schema version, source value, product-quality values, sensor bounds,
`process_temperature_k > air_temperature_k`, and Kafka key equality to `machine_code`.

Canonical selection for repeated valid `event_id` values is deterministic:

1. `source_kafka_timestamp`
2. `source_kafka_topic`
3. `source_kafka_partition`
4. `source_kafka_offset`
5. `payload_sha256`

## Gold Contract

Gold is descriptive analytics only. It reads canonical Silver and writes exactly:

- `data/gold/machine_summary/`
- `data/gold/machine_windows/`
- `data/gold/fleet_summary/`

Gold does not contain failure predictions, anomaly scores, risk scores, health scores, SHAP values,
or model outputs.

## Checkpoint Behavior

Bronze is the only Structured Streaming query. It uses available-now execution and Spark
checkpointing. For a new checkpoint, `startingOffsets=earliest` controls replay. Once a checkpoint
exists, Spark resumes from checkpointed Kafka offsets.

Silver and Gold are deterministic snapshot rebuilds over Parquet. They do not connect to Kafka and
do not require the Spark Kafka connector.

## Docker Services

`docker-compose.yml` defines only:

- `kafka`: official Apache Kafka 4.3.1 image, KRaft mode, local host listener bound to `127.0.0.1`
- `spark`: official Apache Spark 4.0.4 image, local execution container for Spark jobs

The Kafka named volume is retained across normal `docker compose down`. Avoid `docker compose down -v`
unless intentionally resetting local Kafka state.

## Deliberately Outside This Repository

This focused repository excludes runtime microservices and cross-domain implementation:

- API/backend serving
- frontend/dashboard
- PostgreSQL operational persistence
- ML training, ML inference, anomaly detection, drift monitoring, SHAP, and MLflow
- Ollama or local copilot behavior
- cloud storage, Delta Lake, Iceberg, HDFS, or Databricks

Those areas belong to the full platform monorepo linked above.

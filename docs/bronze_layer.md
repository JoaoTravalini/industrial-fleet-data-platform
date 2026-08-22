# Bronze Layer

Bronze is the raw lineage layer. It is implemented in
`pipelines/streaming/bronze_ingestion.py` as a Spark Structured Streaming available-now query from
Kafka to Parquet.

## Purpose

Bronze preserves every Kafka record exactly enough to support replay analysis, audit, and later
business validation. It does not parse telemetry fields, deduplicate business events, quarantine
invalid payloads, or compute analytics.

## Source Coordinates

Bronze preserves the Kafka source coordinate:

```text
kafka_topic + kafka_partition + kafka_offset
```

These fields identify the Kafka record. Duplicate Kafka coordinates in Bronze are invalid because
they would mean the same source record was persisted more than once.

Duplicate `event_id` values at different Kafka coordinates are allowed in Bronze. That is business
deduplication work, and it belongs to Silver.

## Schema Fields

Bronze records contain:

- `kafka_topic`
- `kafka_partition`
- `kafka_offset`
- `kafka_timestamp`
- `kafka_key`
- `raw_value`
- `bronze_ingested_at`
- `payload_sha256`

`raw_value` is the Kafka value cast to a UTF-8 string. `payload_sha256` is computed from
`raw_value` and serves as payload identity/integrity evidence.

## Storage And Checkpoints

Bronze writes Parquet to:

```text
data/bronze/telemetry/
```

Spark Structured Streaming checkpoints are written to:

```text
data/checkpoints/spark/bronze_telemetry/
```

Both locations are generated runtime data and are ignored by Git.

## Configuration

The static Spark configuration is tracked in `pipelines/streaming/spark_config.json`:

- Spark version: `4.0.4`
- Spark master: `local[2]`
- Kafka connector: `org.apache.spark:spark-sql-kafka-0-10_2.13:4.0.4`
- Kafka bootstrap server inside Docker: `kafka:29092`
- starting offsets: `earliest`
- `failOnDataLoss`: `true`
- output format: `parquet`
- output mode: `append`
- time zone: `UTC`

The host Python environment does not install PySpark. Spark execution happens inside the Docker
Spark image.

## Commands

Start Kafka and Spark:

```powershell
docker compose up -d kafka spark
```

Run Bronze ingestion:

```powershell
.\.venv\Scripts\python.exe scripts/run_spark_bronze_docker.py
```

Inspect persisted Bronze data from inside Spark:

```powershell
docker compose exec -T spark /opt/spark/bin/spark-submit /workspace/scripts/inspect_spark_bronze.py
```

Run the Docker-backed Bronze validator:

```powershell
.\.venv\Scripts\python.exe scripts/check_spark_bronze.py
```

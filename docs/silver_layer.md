# Silver Layer

Silver is the validated canonical business-event layer. It is implemented in
`pipelines/streaming/silver_transformation.py` as a deterministic Spark snapshot rebuild over
Bronze Parquet.

## Bronze Versus Silver

Bronze is source-faithful records. It keeps Kafka metadata and raw payloads.

Silver is validated canonical business events. It parses Bronze `raw_value`, applies the telemetry
contract, preserves source lineage, deduplicates by business identity, audits repeated valid
events, and quarantines invalid records.

## Inputs And Outputs

Silver reads:

```text
data/bronze/telemetry/
```

Silver writes:

- `data/silver/telemetry/`: canonical valid records
- `data/silver/duplicates/`: valid duplicate audit records
- `data/silver/quarantine/`: invalid raw records with rejection reasons

All outputs are Parquet runtime datasets and are ignored by Git.

## Validation Behavior

Silver validates:

- exact required telemetry field set
- JSON object structure
- `schema_version == "1.0"`
- UUID-shaped `event_id`
- `machine_code` from `MCH-0001` through `MCH-0100`
- positive `sequence_number`
- UTC `event_time` ending in `Z`
- `source == "synthetic_simulator"`
- `product_quality_type` in `L`, `M`, `H`
- finite sensor values within simulator guardrails
- `process_temperature_k > air_temperature_k`
- Kafka key equals telemetry `machine_code`

Spark uses explicit schema parsing plus scalar token checks so booleans and quoted strings are not
accepted as numeric telemetry.

## Canonical Schema

Canonical Silver keeps the telemetry fields with typed values and adds source lineage:

- `source_kafka_topic`
- `source_kafka_partition`
- `source_kafka_offset`
- `source_kafka_timestamp`
- `source_kafka_key`
- `bronze_ingested_at`
- `payload_sha256`

It does not keep `raw_value`; Bronze remains the raw record layer.

## Deduplication

Business event identity is `event_id`. Valid repeated `event_id` records are not invalid telemetry.
Silver keeps one canonical row and writes later valid records to the duplicate audit dataset.

Canonical selection is deterministic:

1. `source_kafka_timestamp` ascending
2. `source_kafka_topic` ascending
3. `source_kafka_partition` ascending
4. `source_kafka_offset` ascending
5. `payload_sha256` ascending with nulls last

The duplicate audit dataset also records the canonical source Kafka coordinate.

## Quarantine

Invalid rows are written to `data/silver/quarantine/` with:

- Kafka topic, partition, offset, timestamp, and key
- raw payload
- payload hash
- Bronze ingestion timestamp
- parsed `event_id` and `machine_code` when available
- stable machine-readable `rejection_reasons`

Quarantine is not a duplicate bucket. Duplicates are valid business-event repeats and are audited
separately.

## Accounting Invariants

Silver checks:

```text
Bronze rows = quarantine rows + valid pre-dedup rows
valid pre-dedup rows = canonical Silver rows + duplicate audit rows
Bronze rows = quarantine rows + canonical Silver rows + duplicate audit rows
```

## Commands

Run the snapshot rebuild:

```powershell
.\.venv\Scripts\python.exe scripts/run_spark_silver_docker.py
```

Run the Docker-backed Silver validator:

```powershell
.\.venv\Scripts\python.exe scripts/check_spark_silver.py
```

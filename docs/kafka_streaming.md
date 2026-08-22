# Kafka Streaming

Kafka is the local event-ingestion boundary for deterministic synthetic telemetry. The implemented
configuration is tracked in `services/streaming/kafka_config.json`, and the static representative
summary is tracked in `reports/streaming/kafka_integration_summary.json`.

## Implemented Scope

- Apache Kafka image: `apache/kafka:4.3.1`
- deployment mode: single-node KRaft broker/controller
- host bootstrap server: `localhost:9092`
- Docker-network bootstrap server: `kafka:29092`
- topic: `industrial.telemetry.v1`
- partitions: `3`
- replication factor: `1`
- topic auto-creation: disabled
- serialization: UTF-8 JSON
- message key: UTF-8 `machine_code`

Kafka is not used as a model-serving bus in this repository. It only carries validated simulator
events into the Spark Bronze ingestion path.

## Event Metadata

Kafka assigns metadata when a record is written:

- topic
- partition
- offset
- timestamp
- key

The tuple `(topic, partition, offset)` is the Kafka source coordinate. It identifies the Kafka
record location. This is different from:

- business event identity: `event_id`
- payload identity: `payload_sha256`

The same business `event_id` may appear at different Kafka offsets. Bronze must preserve both
records; Silver later chooses one canonical valid business event and audits the rest.

## Producer And Consumer Utilities

`services/streaming/kafka.py` contains:

- static config loading and validation
- idempotent topic creation helpers
- producer and consumer factories
- telemetry serialization/deserialization
- message-key validation
- finite-batch produce/consume helpers
- deterministic smoke-flow validation helpers

`confluent-kafka==2.15.0` is the only host runtime dependency required for Kafka client behavior.

## Commands

Start infrastructure:

```powershell
docker compose up -d kafka
```

Create or verify the topic:

```powershell
.\.venv\Scripts\python.exe scripts/setup_kafka.py
```

Produce deterministic telemetry:

```powershell
.\.venv\Scripts\python.exe scripts/produce_telemetry_kafka.py --machines 2 --events-per-machine 3
```

Consume a finite sample with an explicit group:

```powershell
.\.venv\Scripts\python.exe scripts/consume_telemetry_kafka.py --group-id manual-review --from-beginning --max-messages 5 --timeout-seconds 10
```

Validate Kafka integration when the broker is running:

```powershell
.\.venv\Scripts\python.exe scripts/check_kafka.py
```

## Safety Notes

The host port is bound to `127.0.0.1`. Kafka state is stored in the named Docker volume
`industrial_fleet_kafka_data`. Normal cleanup should use `docker compose down` or
`docker compose stop`; `docker compose down -v` intentionally deletes local Kafka state.

# Telemetry Simulator

The simulator creates deterministic synthetic industrial telemetry for local data-engineering
demonstrations. It is implemented in `services/simulator/telemetry.py` and its explicit contract is
tracked in `services/simulator/telemetry_contract.json`.

The generated data is synthetic generated telemetry. It is not real industrial telemetry, not
manufacturer telemetry, not UCI AI4I data, and not a physically validated equipment simulation.

## Event Contract

Every telemetry event contains exactly these fields, in deterministic serialization order:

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

`schema_version` is currently `1.0`. `source` is always `synthetic_simulator`.

## Identity And Ordering

`event_id` is a deterministic UUID5 derived from:

```text
schema_version | machine_code | sequence_number | event_time
```

The same seed changes sensor values but does not change identity for the same machine, sequence
number, and timestamp. This is intentional: event identity describes the business observation slot,
not the random sensor realization.

Events are ordered by `event_time`, then `machine_code`. `sequence_number` starts at `1` for each
machine and increases without gaps in a generated batch.

## Machine And Sensor Fields

Machine codes use `MCH-XXXX` from `MCH-0001` through `MCH-0100`.

The AI4I-compatible operational sensor fields are:

- `air_temperature_k`
- `process_temperature_k`
- `rotational_speed_rpm`
- `torque_nm`
- `tool_wear_min`

Additional streaming sensor fields are:

- `vibration_mm_s`
- `pressure_bar`

The simulator enforces finite guardrail bounds and keeps `process_temperature_k` above
`air_temperature_k`. `tool_wear_min` never decreases for a machine within a simulation.

## Determinism

Defaults are:

- seed: `42`
- start time: `2026-01-01T00:00:00Z`
- interval: `5` seconds
- sample machines: `10`
- events per sample machine: `10`

The same configuration produces byte-identical JSONL output. The tracked fixture is
`data/sample/telemetry_events.jsonl`, and its representative summary is
`reports/telemetry/simulator_summary.json`.

## Commands

Generate a custom JSONL batch:

```powershell
.\.venv\Scripts\python.exe scripts/simulate_telemetry.py --machines 2 --events-per-machine 3
```

Regenerate the tracked canonical sample:

```powershell
.\.venv\Scripts\python.exe scripts/generate_telemetry_sample.py
```

Validate the tracked sample and summary:

```powershell
.\.venv\Scripts\python.exe scripts/check_telemetry_simulator.py
```

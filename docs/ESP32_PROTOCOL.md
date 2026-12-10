# ESP32 PROTOCOL — Host ↔ Node Contract

Status: CONTRACT for the reference firmware in `firmware/esp32_ac_node/`.
The firmware is not yet compiled or hardware-tested; this document defines
the intended wire format so host and firmware can be completed independently.

## 1. Transport

USB serial, 115200 baud, newline-delimited JSON (one object per line).
Wi-Fi/MQTT transport is a future revision and must keep the same payloads.

## 2. Host → Node commands

```json
{"cmd":"send_ir","protocol":"GREE","power":true,"mode":"COOL","setpoint_c":25,"fan":"AUTO","carrier_khz":38,"raw_hex":"09096050002000e0"}
```

| Field | Type | Meaning |
|---|---|---|
| `cmd` | string | Only `send_ir` is defined in the reference firmware |
| `protocol` | string | `GREE`, `CARRIER_AC`, `CARRIER_AC64`, or `MIDEA` (must match `acsim.ir` registry keys) |
| `power` | bool | Requested power state; subject to compressor min on/off timers |
| `mode` | string | `OFF`, `COOL`, `DRY`, `FAN`, `HEAT` (from `acsim.core.AcMode`) |
| `setpoint_c` | int | Clamped host-side to the protocol range before sending |
| `fan` | string | `AUTO`, `LOW`, `MEDIUM`, `HIGH` |
| `carrier_khz` | int | IR carrier, default 38 |
| `raw_hex` | string | Frame bytes from `acsim.ir` serializer: 16 hex chars (GREE/CARRIER_AC), 12 hex chars (MIDEA) |

The host serializer is the single source of truth for frame bytes; the node
must not rebuild frames from fields. Node-side, `raw_hex` is parsed into a
state buffer and handed to the IRremoteESP8266 protocol sender
(pending signature verification — see firmware file).

## 3. Node → Host responses

Acknowledgement (one line):

```json
{"ok":true}
```

Errors (one line): `{"error":"SAFE_MODE"}` (invalid sensor state),
`{"error":"COMPRESSOR_PROTECTION"}` (min on/off timer active),
`{"error":"IR_TRANSMIT_FAILED"}` (bad frame/protocol for this firmware).

Telemetry (every 5 s):

```json
{"temp_c":27.4,"rh_pct":38.2,"compressor_on":true,"safe_mode":false}
```

`temp_c`/`rh_pct` are `null` when the sensor read fails; `safe_mode` then
is `true` and the node refuses `send_ir` commands.

## 4. Safety behavior at the node

- Boot state is safe mode until the first valid sensor sample.
- Setpoints outside 16–30 °C are rejected.
- Power transitions inside the compressor protection window
  (`MIN_ON_SEC` / `MIN_OFF_SEC`, ASSUMED 180 s) are rejected with
  `COMPRESSOR_PROTECTION`; see `docs/SAFETY_REQUIREMENTS.md`.

## 5. Python-side record keeping

Every host-side transmission attempt is recorded with
`ControlCommandRecord` (`acsim/canonical.py`): the requested state, the
serialized frame, and `transmission_ok=False` / `measured_state=None`
until hardware acknowledgement exists. An `{"ok":true}` reply proves the
node accepted the command for transmission — it does not prove the AC
unit received it. Physical confirmation requires power-meter delta or an
IR feedback receiver.

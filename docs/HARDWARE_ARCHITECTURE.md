# HARDWARE ARCHITECTURE — ESP32 AC Node

Status: DESIGN DOCUMENT (evidence level: `REFERENCE_DATA` + `ASSUMED` design
choices). No hardware has been built or measured under this project yet.
Nothing in this document is a measurement result.

## 1. Role of the node

The ESP32 node is a sensing + IR-transmit peripheral for the existing split
AC. It does **not** switch mains power and does **not** modify the AC
internals. All control reaches the AC through its own IR remote receiver,
so the unit's factory protections stay in the loop.

```
[Room sensor] --I2C/UART--> [ESP32 node] --38 kHz IR--> [AC indoor unit]
[Power meter] --UART------^        |
                                   +-- USB serial / Wi-Fi --> Host (Python)
```

## 2. Sensing channel

| Quantity | Reference part class (ASSUMED choice) | Interface | Notes |
|---|---|---|---|
| Indoor temperature + RH | DHT22 (firmware sketch) or SHT3x | 1-Wire GPIO / I2C | Accuracy ±0.5 °C class; must be placed away from supply airflow |
| Electrical power / energy | PZEM-004T class module (design candidate) | UART Modbus | Optional; enables REAL_MEASURED energy instead of simulation |

Placement rules: sensor height 1.2–1.8 m, shaded from sun and curtains,
≥1 m from the AC supply stream, not on an exterior wall surface.

## 3. Actuation channel

- IR LED driven from a GPIO via transistor stage, 38 kHz carrier.
- Protocol senders come from IRremoteESP8266 (Apache-2.0); frame bytes are
  produced and verified host-side by `acsim/ir` (GREE, CARRIER_AC, MIDEA)
  and sent to the node as hex (see `docs/ESP32_PROTOCOL.md`).
- The node transmits only; it cannot confirm the AC received a command.
  Confirmation requires a power-meter delta or an IR receiver on the node
  (optional feedback receiver is a future revision).

## 4. Compute and link

- ESP32-WROOM-32 class module (design choice).
- Host link v1: USB serial JSON (matches the reference sketch).
- Host link v2 (future): MQTT over Wi-Fi; out of scope for the reference
  firmware in `firmware/esp32_ac_node/`.

## 5. Power

5 V USB supply for the node. The node must never be powered from the AC
indoor unit's internal rails.

## 6. Outdoor unit

No node hardware touches the outdoor unit. Outdoor temperature comes from
the weather file/sensor on the host side; a future outdoor sensor is
optional and separate.

## 7. Known gaps (honest list)

1. Firmware protocol senders are stubbed pending IRremoteESP8266 signature
   verification against the installed library version.
2. Power-meter integration is designed, not implemented or calibrated.
3. No loopback/echo validation of IR transmission exists yet; host-side
   records keep `transmission_ok=False` until hardware confirms.

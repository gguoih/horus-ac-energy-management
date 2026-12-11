// HORUS ESP32 AC Node — REFERENCE FIRMWARE
// Status: DESIGN REFERENCE ONLY. Not compiled or hardware-tested in the
// development environment (no ESP32 toolchain/hardware present).
// Verify every IRremoteESP8266 call signature against the installed
// library version before flashing. See docs/ESP32_PROTOCOL.md and
// docs/SAFETY_REQUIREMENTS.md.
//
// Control path: Python (acsim/ir) serializes/verifies frames offline;
// this node receives structured JSON commands over USB serial and
// transmits IR. The node never switches mains power directly; the AC
// unit's own remote receiver remains the only power actuator.

#include <Arduino.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <IRremoteESP8266.h>
#include <IRsend.h>
#include <esp_task_wdt.h>

#define DHT_PIN 4
#define DHT_TYPE DHT22
#define IR_TX_PIN 5

#define SERIAL_BAUD 115200
#define TELEMETRY_PERIOD_MS 5000UL

// Compressor protection (ASSUMED design values, validate per AC manual).
#define MIN_ON_SEC 180UL
#define MIN_OFF_SEC 180UL

// Indoor temperature sanity band (mirrors SafetyManager defaults).
#define MAX_INDOOR_TEMP_C 45.0f
#define MIN_INDOOR_TEMP_C 10.0f

#define SETPOINT_MIN_C 16
#define SETPOINT_MAX_C 30

DHT dht(DHT_PIN, DHT_TYPE);
IRsend irsend(IR_TX_PIN);

static bool compressorOn = false;
static bool safeMode = true;  // fail-safe until first valid sensor sample
static unsigned long lastStateChangeMs = 0;
static unsigned long lastTelemetryMs = 0;

static bool readEnvironment(float &tempC, float &rhPct) {
  tempC = dht.readTemperature();
  rhPct = dht.readHumidity();
  if (isnan(tempC) || isnan(rhPct)) {
    safeMode = true;
    return false;
  }
  if (tempC > MAX_INDOOR_TEMP_C || tempC < MIN_INDOOR_TEMP_C) {
    safeMode = true;
    return false;
  }
  safeMode = false;
  return true;
}

static bool compressorTransitionAllowed(bool wantOn) {
  if (wantOn == compressorOn) {
    return true;
  }
  const unsigned long elapsedSec =
      (millis() - lastStateChangeMs) / 1000UL;
  return wantOn ? (elapsedSec >= MIN_OFF_SEC) : (elapsedSec >= MIN_ON_SEC);
}

static int hexNibble(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  if (c >= 'a' && c <= 'f') return c - 'a' + 10;
  if (c >= 'A' && c <= 'F') return c - 'A' + 10;
  return -1;
}

// VERIFY: protocol sender signatures against installed IRremoteESP8266.
// Python serializers (acsim/ir) produce the frame bytes; the host sends
// them as raw_hex for transmission and keeps its own copy for the
// command record. Library senders take the state buffer directly.
static bool transmitIR(const JsonObject &cmd) {
  const char *protocol = cmd["protocol"] | "";
  const int setpoint = cmd["setpoint_c"] | 25;
  if (setpoint < SETPOINT_MIN_C || setpoint > SETPOINT_MAX_C) {
    return false;
  }

  const char *rawHex = cmd["raw_hex"] | "";
  const size_t hexLen = strlen(rawHex);
  size_t expectedBytes = 8;
  if (strcmp(protocol, "MIDEA") == 0) {
    expectedBytes = 6;
  } else if (strcmp(protocol, "LG") == 0 || strcmp(protocol, "LG2") == 0) {
    expectedBytes = 4;  // 28-bit LG state, little-endian
  } else if (strcmp(protocol, "SAMSUNG_AC") == 0) {
    expectedBytes = 14;  // two 7-byte sections
  } else if (strcmp(protocol, "HISENSE_AUD") == 0) {
    expectedBytes = 14;  // Hisense AUD frame, XOR checksum in byte 13
  } else if (strcmp(protocol, "TCL112AC") == 0) {
    expectedBytes = 14;  // TCL112AC normal frame, sum checksum in byte 13
  }
  if (hexLen != expectedBytes * 2) {
    return false;
  }

  uint8_t state[14] = {0};
  for (size_t i = 0; i < expectedBytes; i++) {
    const int hi = hexNibble(rawHex[2 * i]);
    const int lo = hexNibble(rawHex[2 * i + 1]);
    if (hi < 0 || lo < 0) {
      return false;
    }
    state[i] = static_cast<uint8_t>((hi << 4) | lo);
  }

  if (strcmp(protocol, "GREE") == 0) {
    // irsend.sendGree(state, 8, 0);
    return false;  // pending library signature verification
  }
  if (strcmp(protocol, "CARRIER_AC") == 0 ||
      strcmp(protocol, "CARRIER_AC64") == 0) {
    // irsend.sendCarrierAc64(state, 8, 0);
    return false;
  }
  if (strcmp(protocol, "MIDEA") == 0) {
    // irsend.sendMidea(state, 6, 0);
    return false;
  }
  if (strcmp(protocol, "LG") == 0 || strcmp(protocol, "LG2") == 0) {
    // LG frame is a 28-bit little-endian state value, not a buffer:
    // uint32_t lgRaw28 = state[0] | state[1] << 8 | state[2] << 16 | state[3] << 24;
    // irsend.sendLG(lgRaw28, 28, 0);
    return false;  // pending library signature verification
  }
  if (strcmp(protocol, "SAMSUNG_AC") == 0) {
    // irsend.sendSamsungAC(state, 14, 0);
    return false;  // pending library signature verification
  }
  if (strcmp(protocol, "HISENSE_AUD") == 0) {
    // No IRremoteESP8266 sender exists for Hisense AUD; transmission
    // requires a custom raw-timing sender (mark/space per HeatpumpIR
    // reference timings) verified against the installed library.
    return false;  // pending custom sender + HIL verification
  }
  if (strcmp(protocol, "TCL112AC") == 0) {
    // irsend.sendTcl112Ac(state, 14, 0);
    return false;  // pending library signature verification
  }
  return false;
}

static void handleCommand(const JsonObject &cmd) {
  const char *action = cmd["cmd"] | "";
  if (strcmp(action, "send_ir") != 0) {
    return;
  }
  if (safeMode) {
    Serial.println("{\"error\":\"SAFE_MODE\"}");
    return;
  }
  const bool wantOn = cmd["power"] | false;
  if (!compressorTransitionAllowed(wantOn)) {
    Serial.println("{\"error\":\"COMPRESSOR_PROTECTION\"}");
    return;
  }
  if (!transmitIR(cmd)) {
    Serial.println("{\"error\":\"IR_TRANSMIT_FAILED\"}");
    return;
  }
  if (wantOn != compressorOn) {
    compressorOn = wantOn;
    lastStateChangeMs = millis();
  }
  Serial.println("{\"ok\":true}");
}

static void sendTelemetry() {
  float tempC = NAN;
  float rhPct = NAN;
  const bool valid = readEnvironment(tempC, rhPct);
  JsonDocument doc;
  doc["temp_c"] = valid ? tempC : nullptr;
  doc["rh_pct"] = valid ? rhPct : nullptr;
  doc["compressor_on"] = compressorOn;
  doc["safe_mode"] = safeMode;
  serializeJson(doc, Serial);
  Serial.println();
}

void setup() {
  Serial.begin(SERIAL_BAUD);
  dht.begin();
  irsend.begin();
  esp_task_wdt_init(10, true);
  esp_task_wdt_add(nullptr);
  lastStateChangeMs = millis();
}

void loop() {
  esp_task_wdt_reset();

  if (Serial.available() > 0) {
    JsonDocument doc;
    DeserializationError err = deserializeJson(doc, Serial);
    if (!err && doc.is<JsonObject>()) {
      handleCommand(doc.as<JsonObject>());
    }
  }

  if (millis() - lastTelemetryMs >= TELEMETRY_PERIOD_MS) {
    lastTelemetryMs = millis();
    sendTelemetry();
  }
}

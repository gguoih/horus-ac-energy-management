// HORUS ESP32 AC Node — firmware (PlatformIO, two sensor build variants).
// Build: pio run -d firmware/esp32_ac_node   (envs: dht22, sht31)
// Status: compiles against IRremoteESP8266 2.9.0; physical IR transmission
// is NOT hardware-verified yet (HIL is phase R11b). See
// docs/ESP32_PROTOCOL.md and docs/SAFETY_REQUIREMENTS.md.
//
// Control path: Python (acsim/ir) serializes/verifies frames offline;
// this node receives structured JSON commands over USB serial and
// transmits IR. The node never switches mains power directly; the AC
// unit's own remote receiver remains the only power actuator.

#include <Arduino.h>
#include <ArduinoJson.h>
#include <IRremoteESP8266.h>
#include <IRsend.h>
#include <esp_task_wdt.h>

#if defined(USE_SHT31)
#include <Adafruit_SHT31.h>
#include <Wire.h>
#else
#include <DHT.h>
#endif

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

#if defined(USE_SHT31)
Adafruit_SHT31 sht31;
#else
DHT dht(DHT_PIN, DHT_TYPE);
#endif
IRsend irsend(IR_TX_PIN);

static bool compressorOn = false;
static bool safeMode = true;  // fail-safe until first valid sensor sample
static unsigned long lastStateChangeMs = 0;
static unsigned long lastTelemetryMs = 0;

static bool readEnvironment(float &tempC, float &rhPct) {
#if defined(USE_SHT31)
  tempC = sht31.readTemperature();
  rhPct = sht31.readHumidity();
#else
  tempC = dht.readTemperature();
  rhPct = dht.readHumidity();
#endif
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

// Hisense AUD raw timing sender (no IRremoteESP8266 sender exists).
// Timings (38 kHz, MSB first, two 7-byte sections separated by an 8140us
// space) from ToniA arduino-heatpumpir HisenseHeatpumpIR (protocol fact).
static void sendHisenseAudRaw(const uint8_t state[14]) {
  const uint16_t kHdrMark = 9060, kHdrSpace = 4550, kBitMark = 520;
  const uint16_t kZeroSpace = 630, kOneSpace = 1700, kMsgSpace = 8140;
  uint16_t raw[230];
  uint16_t n = 0;
  raw[n++] = kHdrMark;
  raw[n++] = kHdrSpace;
  for (uint16_t sec = 0; sec < 2; sec++) {
    for (uint16_t i = 0; i < 7; i++) {
      const uint8_t byteVal = state[sec * 7 + i];
      for (int8_t bit = 7; bit >= 0; bit--) {
        raw[n++] = kBitMark;
        raw[n++] = (byteVal & (1u << bit)) ? kOneSpace : kZeroSpace;
      }
    }
    if (sec == 0) {
      raw[n++] = kBitMark;
      raw[n++] = kMsgSpace;
    }
  }
  raw[n++] = kBitMark;
  irsend.sendRaw(raw, n, 38);
}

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
  } else if (strcmp(protocol, "KELON168") == 0) {
    expectedBytes = 21;  // Kelon168 168-bit state (6+8+7 sections)
  }
  if (hexLen != expectedBytes * 2) {
    return false;
  }

  uint8_t state[21] = {0};
  for (size_t i = 0; i < expectedBytes; i++) {
    const int hi = hexNibble(rawHex[2 * i]);
    const int lo = hexNibble(rawHex[2 * i + 1]);
    if (hi < 0 || lo < 0) {
      return false;
    }
    state[i] = static_cast<uint8_t>((hi << 4) | lo);
  }

  if (strcmp(protocol, "GREE") == 0) {
    irsend.sendGree(state, 8, 0);
    return true;
  }
  if (strcmp(protocol, "CARRIER_AC") == 0 ||
      strcmp(protocol, "CARRIER_AC64") == 0) {
    // sendCarrierAC64 takes a 64-bit value (MSB first); Python
    // serializer packs the frame big-endian (acsim/ir/carrier.py).
    uint64_t carrier64 = 0;
    for (size_t i = 0; i < 8; i++) {
      carrier64 = (carrier64 << 8) | state[i];
    }
    irsend.sendCarrierAC64(carrier64, 64, 0);
    return true;
  }
  if (strcmp(protocol, "MIDEA") == 0) {
    // sendMidea takes a 48-bit value, most significant byte first;
    // Python serializer packs the frame big-endian (acsim/ir/midea.py).
    uint64_t midea48 = 0;
    for (size_t i = 0; i < 6; i++) {
      midea48 = (midea48 << 8) | state[i];
    }
    irsend.sendMidea(midea48, 48, 0);
    return true;
  }
  if (strcmp(protocol, "LG") == 0 || strcmp(protocol, "LG2") == 0) {
    // 28-bit little-endian state value (not a buffer).
    const uint32_t lgRaw28 = static_cast<uint32_t>(state[0]) |
        (static_cast<uint32_t>(state[1]) << 8) |
        (static_cast<uint32_t>(state[2]) << 16) |
        (static_cast<uint32_t>(state[3]) << 24);
    irsend.sendLG(lgRaw28, 28, 0);
    return true;
  }
  if (strcmp(protocol, "SAMSUNG_AC") == 0) {
    irsend.sendSamsungAC(state, 14, 0);
    return true;
  }
  if (strcmp(protocol, "HISENSE_AUD") == 0) {
    sendHisenseAudRaw(state);
    return true;
  }
  if (strcmp(protocol, "TCL112AC") == 0) {
    irsend.sendTcl112Ac(state, 14, 0);
    return true;
  }
  if (strcmp(protocol, "KELON168") == 0) {
    irsend.sendKelon168(state, 21, 0);
    return true;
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
  if (valid) {
    doc["temp_c"] = tempC;
    doc["rh_pct"] = rhPct;
  } else {
    doc["temp_c"] = nullptr;
    doc["rh_pct"] = nullptr;
  }
  doc["compressor_on"] = compressorOn;
  doc["safe_mode"] = safeMode;
  serializeJson(doc, Serial);
  Serial.println();
}

void setup() {
  Serial.begin(SERIAL_BAUD);
#if defined(USE_SHT31)
  Wire.begin();
  sht31.begin(0x44);
#else
  dht.begin();
#endif
  irsend.begin();
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
  const esp_task_wdt_config_t wdtConfig = {
      .timeout_ms = 10000, .idle_core_mask = 0, .trigger_panic = true};
  esp_task_wdt_init(&wdtConfig);
#else
  esp_task_wdt_init(10, true);
#endif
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

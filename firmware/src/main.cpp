#include <Arduino.h>
#include <ArduinoJson.h>
#include <ArduinoHttpClient.h>
#include <TinyGsmClient.h>
#include <ESP_SSLClient.h>
#include <Preferences.h>
#include <esp_flash_encrypt.h>
#include <esp_secure_boot.h>
#include <nvs_flash.h>
#include <sys/time.h>
#include "tracker_core.h"
#include "tracking_policy.h"
#include "offline_queue.h"

constexpr int ModemRx = 26, ModemTx = 27, ModemPowerKey = 4, ModemDtr = 25, Led = 12, BatteryAdc = 35;
HardwareSerial modemSerial(1);
TinyGsm modem(modemSerial);
TinyGsmClient tcp(modem);
ESP_SSLClient tls;
Preferences credentials;
OfflineQueue queue;
h6::Motion motion;
h6::NoMotionSensor motionSensor;
JsonDocument config;
String host, deviceId, deviceToken, apn, rootCa;
uint32_t lastSample = 0, lastSync = 0, lastProbe = 0, retryMs = 10000;
bool firstSample = true, firstSync = true, hasFix = false, storageFault = false;
bool localTheft = false;
float batteryPct = 0;

void halt(const char* reason) {
  Serial.println(reason);
  while (true) { digitalWrite(Led, !digitalRead(Led)); delay(300); }
}

bool secureStorage() {
#ifndef H6_ALLOW_UNENCRYPTED_DEV_STORAGE
#if !defined(CONFIG_NVS_ENCRYPTION) || (!defined(CONFIG_SECURE_BOOT_V1_ENABLED) && !defined(CONFIG_SECURE_BOOT_V2_ENABLED))
  Serial.println("Release requires an Arduino/ESP-IDF framework rebuilt with secure boot and CONFIG_NVS_ENCRYPTION; stock framework is bench-only.");
  return false;
#else
  // Release deliberately fails closed on boards that were not securely manufactured.
  if (!esp_flash_encryption_enabled() || !esp_secure_boot_enabled()) return false;
  const esp_partition_t* keys = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_NVS_KEYS, "nvs_keys");
  if (!keys) return false;
  nvs_sec_cfg_t cfg;
  esp_err_t err = nvs_flash_read_security_cfg(keys, &cfg);
  if (err == ESP_ERR_NVS_KEYS_NOT_INITIALIZED) err = nvs_flash_generate_keys(keys, &cfg);
  if (err != ESP_OK || nvs_flash_secure_init_partition("secure", &cfg) != ESP_OK) return false;
#endif
#else
  Serial.println("DEVELOPMENT BUILD: credential storage is not encrypted; bench use only.");
  if (nvs_flash_init_partition("secure") != ESP_OK) return false;
#endif
  return credentials.begin("tracker", false, "secure");
}

bool validProvision(const JsonDocument& doc) {
  String h = doc["host"] | "", d = doc["device_id"] | "", t = doc["token"] | "", a = doc["apn"] | "", ca = doc["root_ca"] | "";
  if (h.length() < 5 || h.length() > 63 || d.length() < 1 || d.length() > 64 || t.length() < 32 || t.length() > 128 || a.length() < 1 || a.length() > 100 || ca.length() < 100) return false;
  for (char c : h) if (!(isalnum(c) || c == '-' || c == '.')) return false;
  for (char c : d) if (!(isalnum(c) || c == '-' || c == '_')) return false;
  for (char c : t) if (!(isalnum(c) || c == '-' || c == '_')) return false;
  for (char c : a) if (!(isalnum(c) || c == '-' || c == '.')) return false;
  return ca.startsWith("-----BEGIN CERTIFICATE-----");
}

void loadCredentials() {
  JsonDocument doc;
  String stored = credentials.getString("provision", "");
  if (deserializeJson(doc, stored) || !validProvision(doc)) {
    Serial.println("Awaiting provisioning JSON over USB serial (no echo). See firmware/README.md.");
    String line;
    while (true) {
      if (!Serial.available()) { delay(10); continue; }
      char c = Serial.read();
      if (c == '\n') {
        if (!deserializeJson(doc, line) && validProvision(doc)) {
          if (credentials.putString("provision", line) != line.length()) halt("Credential write failed.");
          line = ""; break;
        }
        Serial.println("Invalid provisioning payload."); line = "";
      } else if (line.length() < 8192) line += c;
      else { line = ""; Serial.println("Provisioning payload too large."); }
    }
  }
  host = doc["host"].as<String>(); deviceId = doc["device_id"].as<String>();
  deviceToken = doc["token"].as<String>(); apn = doc["apn"].as<String>(); rootCa = doc["root_ca"].as<String>();
  String savedConfig = credentials.getString("config", "{}");
  deserializeJson(config, savedConfig);
}

float battery() {
  // Divider factor and voltage curve must be calibrated on the actual board/cell.
  const float volts = analogReadMilliVolts(BatteryAdc) * 2.0f / 1000.0f;
  return constrain((volts - 3.3f) / 0.9f * 100.0f, 0.0f, 100.0f);
}

uint32_t trackingInterval(uint32_t now) {
  return h6::trackingInterval(motion, now, String(config["tracking_mode"] | "everyday") == "saver",
                             time(nullptr), config["live_until"] | int64_t(0), localTheft);
}

void probeGps() {
  float lat, lon, speed, hdop;
  int year, month, day, hour, minute, second;
  hasFix = modem.getGPS(&lat, &lon, &speed, nullptr, nullptr, nullptr, &hdop,
                         &year, &month, &day, &hour, &minute, &second);
  if (!hasFix || year < 2025 || year > 2099 || !std::isfinite(lat) || !std::isfinite(lon) ||
      !std::isfinite(speed) || !std::isfinite(hdop) || fabs(lat) > 90 || fabs(lon) > 180 || speed < 0 || speed > 300) { hasFix = false; return; }
  tm utc = {}; utc.tm_year = year - 1900; utc.tm_mon = month - 1; utc.tm_mday = day;
  utc.tm_hour = hour; utc.tm_min = minute; utc.tm_sec = second;
  time_t timestamp = mktime(&utc);
  timeval clock = {timestamp, 0}; settimeofday(&clock, nullptr);
  // SIM7000 CGNSINF speed is km/h (verify against the installed modem revision).
  // TinyGSM returns HDOP, not meters. 5m UERE is a conservative, uncalibrated estimate.
  float accuracy = constrain(hdop * 5.0f, 5.0f, 1000.0f);
  uint32_t now = millis();
  motion.observe(speed, now, motionSensor.triggered());
  JsonVariant fence = config["geofence"];
  localTheft = (config["armed"] | false) && accuracy <= 100 &&
      (speed >= 3 || (!fence.isNull() && h6::outside(lat, lon, fence["lat"], fence["lon"], fence["radius_m"], accuracy)));
  // Local monitoring raises sampling urgency; backend independently derives authoritative alerts.
  if (localTheft) motion.observe(3, now);
  if (!firstSample && !h6::due(now, lastSample, trackingInterval(now))) return;
  JsonDocument p;
  char id[33]; snprintf(id, sizeof(id), "%08lx%08lx%08lx%08lx", (unsigned long)esp_random(), (unsigned long)esp_random(), (unsigned long)esp_random(), (unsigned long)esp_random());
  p["id"] = id; p["timestamp"] = timestamp; p["lat"] = lat; p["lon"] = lon;
  p["speed_kph"] = speed; p["battery_pct"] = batteryPct; p["accuracy_m"] = accuracy;
  if (queue.push(p)) { lastSample = now; firstSample = false; storageFault = false; Serial.println("GPS position saved to queue."); }
  else { storageFault = true; Serial.println("Queue full or unavailable: retained old data; new fix not saved."); }
}

bool synchronize() {
  // Without plausible UTC time, certificate lifetime checking cannot be trusted.
  const time_t now = time(nullptr);
  if (now < 1735689600) return false;
  if (!modem.isNetworkConnected() && !modem.waitForNetwork(15000L)) return false;
  if (!modem.isGprsConnected() && !modem.gprsConnect(apn.c_str(), "", "")) return false;
  tls.setX509Time(now);
  JsonDocument payload;
  JsonArray sent = payload["positions"].to<JsonArray>();
  auto paths = queue.batch(sent);
  payload["gps_status"] = hasFix ? "fix" : "searching";
  payload["battery_pct"] = batteryPct;
  payload["tracking_policy_version"] = 1;
  payload["config_version"] = config["version"] | 0;
  String body; serializeJson(payload, body);
  HttpClient http(tls, host.c_str(), 443);
  http.setHttpResponseTimeout(15000);
  http.beginRequest();
  http.post(("/v1/devices/" + deviceId + "/positions").c_str());
  http.sendHeader("Authorization", "Bearer " + deviceToken);
  http.sendHeader("Content-Type", "application/json");
  http.sendHeader("Content-Length", body.length());
  http.sendHeader("Connection", "close");
  http.beginBody(); http.print(body); http.endRequest();
  int code = http.responseStatusCode();
  if (code != 200) { http.stop(); Serial.printf("Sync failed (%d); queue retained.\n", code); return false; }
  const int length = http.contentLength();
  if (length > 16000) { http.stop(); return false; }
  // AWS responses are bounded by our batch size. Also bound chunked bodies defensively.
  String response;
  const uint32_t started = millis();
  while ((http.connected() || http.available()) && millis() - started < 15000) {
    if (http.available()) {
      response += char(http.read());
      if (response.length() > 16000) { http.stop(); return false; }
      if (length >= 0 && response.length() >= size_t(length)) break;
    } else delay(10);
  }
  http.stop();
  JsonDocument result;
  if (deserializeJson(result, response) || !result["accepted"].is<JsonArray>() || !result["expired"].is<JsonArray>() || !result["config"].is<JsonObject>()) return false;
  String nextConfig; serializeJson(result["config"], nextConfig);
  if (nextConfig != credentials.getString("config", "")) {
    if (credentials.putString("config", nextConfig) != nextConfig.length()) return false;
    config.set(result["config"]);
  }
  queue.acknowledge(sent, paths, result["accepted"].as<JsonArrayConst>(), result["expired"].as<JsonArrayConst>());
  Serial.printf("Sync OK; sent=%u accepted=%u expired=%u; %u queued.\n", unsigned(sent.size()), unsigned(result["accepted"].size()), unsigned(result["expired"].size()), unsigned(queue.files().size()));
  return true;
}

void setup() {
  Serial.begin(115200); pinMode(Led, OUTPUT); digitalWrite(Led, HIGH);
  setenv("TZ", "UTC0", 1); tzset();
  if (!secureStorage()) halt("Secure storage unavailable. Provision secure boot + flash encryption for release, or select h6-dev for bench testing.");
  loadCredentials();
  if (!queue.begin()) halt("LittleFS mount failed; initialize filesystem once, never erase a live queue.");
  // LILYGO T-SIM7000G: hold DTR low to keep the modem UART awake.
  pinMode(ModemDtr, OUTPUT); digitalWrite(ModemDtr, LOW);
  pinMode(ModemPowerKey, OUTPUT); digitalWrite(ModemPowerKey, LOW);
  modemSerial.begin(115200, SERIAL_8N1, ModemRx, ModemTx);
  Serial.println("Checking modem AT response at 115200 baud.");
  // An ESP32 reset need not power off the modem. Do not toggle a responsive modem.
  if (!modem.testAT(3000L)) {
    Serial.println("No AT response; pulsing modem power key.");
    digitalWrite(ModemPowerKey, HIGH); delay(1000); digitalWrite(ModemPowerKey, LOW);
    delay(3000);
    if (!modem.testAT(15000L)) halt("Modem UART not responding; check power, baud rate and board wiring.");
  }
  Serial.println("Modem AT response OK; initializing modem and SIM.");
  if (!modem.init()) {
    Serial.printf("Modem initialization failed; SIM status=%d (1=ready, 2=locked, 0=error).\n", int(modem.getSimStatus()));
    halt("Modem responded to AT but initialization failed.");
  }
  Serial.println("Modem initialization OK.");
  modem.setNetworkMode(38);  // LTE only
  modem.setPreferredMode(1);  // CAT-M (LTE-M)
  // Board GNSS antenna bias via SIM7000 GPIO4; validate on actual board revision.
  modem.sendAT("+SGPIO=0,4,1,1"); modem.waitResponse();
  if (!modem.enableGPS()) halt("GNSS initialization failed.");
  tls.setClient(&tcp); tls.setCACert(rootCa.c_str());
  tls.setSSLVersion(BR_TLS12, BR_TLS12); tls.setTimeout(20);
  analogSetPinAttenuation(BatteryAdc, ADC_11db);
  Serial.println("Tracker started. Credentials are never printed.");
}

void loop() {
  uint32_t now = millis();
  if (h6::due(now, lastProbe, 2000)) {
    lastProbe = now; batteryPct = battery(); probeGps();
  }
  now = millis();
  const uint32_t cadence = retryMs > 10000 ? retryMs : trackingInterval(now);
  if (firstSync || h6::due(now, lastSync, cadence)) {
    firstSync = false;
    bool ok = synchronize(); lastSync = millis();
    retryMs = ok ? 10000 : std::min<uint32_t>(retryMs * 2, 300000);
    // Drain backlog in batches without waiting five minutes between successful uploads.
    if (ok && !queue.files().empty()) lastSync -= cadence - 1000;
  }
  digitalWrite(Led, storageFault ? ((millis() / 250) % 2) : localTheft ? LOW : HIGH);
  delay(20);
}

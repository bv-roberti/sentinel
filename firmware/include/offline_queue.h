#pragma once
#include <ArduinoJson.h>
#include <LittleFS.h>
#include <vector>
#include <algorithm>
#include "tracker_core.h"
#include "queue_path.h"

// One atomic file per immutable event; no destructive queue rewrite on acknowledgment.
class OfflineQueue {
 public:
  bool begin() {
    // A mount failure MUST NOT auto-format: that would erase unacknowledged locations.
    if (!LittleFS.begin(false)) return false;
    if (!LittleFS.exists("/queue") && !LittleFS.mkdir("/queue")) return false;
    if (!LittleFS.exists("/quarantine") && !LittleFS.mkdir("/quarantine")) return false;
    // A fully written temporary file is recoverable; a partial one is quarantined.
    if (LittleFS.exists("/pending.tmp")) {
      JsonDocument doc;
      File file = LittleFS.open("/pending.tmp", "r");
      auto error = deserializeJson(doc, file); file.close();
      if (!error && doc["id"].is<const char*>() && doc["timestamp"].is<uint32_t>()) {
        const auto name = h6::queueName(doc["timestamp"].as<uint32_t>(), doc["id"].as<const char*>());
        if (name.empty()) return false;
        String target = String("/queue/") + name.c_str();
        if (LittleFS.exists(target) || !LittleFS.rename("/pending.tmp", target)) return false;
        Serial.println("Queue pending record recovered.");
      } else {
        LittleFS.rename("/pending.tmp", "/partial-" + String(esp_random()) + ".bad");
      }
    }
    return true;
  }
  std::vector<String> files() {
    std::vector<String> result;
    File dir = LittleFS.open("/queue");
    for (File file = dir.openNextFile(); file; file = dir.openNextFile()) {
      String path = file.path();
      const String name = path.substring(path.lastIndexOf('/') + 1);
      if (h6::queueFile(name.c_str())) result.emplace_back(path);
      file.close();
    }
    std::sort(result.begin(), result.end(), [](const String& a, const String& b) {
      const auto ta = h6::queueTimestamp(a.c_str()), tb = h6::queueTimestamp(b.c_str());
      return ta == tb ? a < b : ta < tb;
    });
    return result;
  }
  bool push(const JsonDocument& event) {
    const auto name = h6::queueName(event["timestamp"].as<uint32_t>(), event["id"] | "");
    if (name.empty()) return false;
    const size_t count = files().size(), total = LittleFS.totalBytes(), used = LittleFS.usedBytes();
    if (count >= h6::MaxQueue || used > total || total - used < 8192) {
      Serial.printf("Queue capacity: files=%u total=%u used=%u.\n", unsigned(count), unsigned(total), unsigned(used));
      return false;
    }
    if (LittleFS.exists("/pending.tmp")) {
      Serial.println("Queue write blocked by pending file; retained for boot recovery.");
      return false;
    }
    File file = LittleFS.open("/pending.tmp", "w");
    if (!file) { Serial.println("Queue temporary file open failed."); return false; }
    const size_t bytes = serializeJson(event, file); file.flush(); file.close();
    if (bytes != measureJson(event)) { Serial.println("Queue temporary file write incomplete."); return false; }
    String target = String("/queue/") + name.c_str();
    if (LittleFS.exists(target)) { Serial.println("Queue target already exists; pending file retained."); return false; }
    if (!LittleFS.rename("/pending.tmp", target)) { Serial.println("Queue commit rename failed; pending file retained."); return false; }
    return true;
  }
  std::vector<String> batch(JsonArray output) {
    std::vector<String> paths;
    for (const auto& path : files()) {
      JsonDocument event;
      File file = LittleFS.open(path, "r");
      auto error = deserializeJson(event, file); file.close();
      if (error || !event["id"].is<const char*>()) {
        const String quarantine = "/quarantine/" + path.substring(path.lastIndexOf('/') + 1);
        if (!LittleFS.exists(quarantine) && LittleFS.rename(path, quarantine))
          Serial.println("Queue corruption: file quarantined; inspect storage.");
        else Serial.println("Queue quarantine failed; original file retained.");
        continue;
      }
      output.add(event.as<JsonObject>()); paths.push_back(path);
      if (paths.size() == 20) break;
    }
    return paths;
  }
  void acknowledge(JsonArray sent, const std::vector<String>& paths, JsonArrayConst accepted, JsonArrayConst expired) {
    for (size_t i = 0; i < paths.size(); ++i) {
      const String id = sent[i]["id"].as<String>();
      bool ack = false;
      for (JsonVariantConst value : accepted) if (value.as<String>() == id) ack = true;
      for (JsonVariantConst value : expired) if (value.as<String>() == id) ack = true;
      if (ack && !LittleFS.remove(paths[i])) Serial.println("Queue delete failed; safe replay next sync.");
    }
  }
};

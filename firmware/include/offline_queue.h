#pragma once
#include <ArduinoJson.h>
#include <LittleFS.h>
#include <vector>
#include <algorithm>
#include "tracker_core.h"

// One atomic file per immutable event; no destructive queue rewrite on acknowledgment.
class OfflineQueue {
 public:
  bool begin() {
    // A mount failure MUST NOT auto-format: that would erase unacknowledged locations.
    if (!LittleFS.begin(false)) return false;
    if (!LittleFS.exists("/queue") && !LittleFS.mkdir("/queue")) return false;
    // A fully written temporary file is recoverable; a partial one is quarantined.
    if (LittleFS.exists("/pending.tmp")) {
      JsonDocument doc;
      File file = LittleFS.open("/pending.tmp", "r");
      auto error = deserializeJson(doc, file); file.close();
      if (!error && doc["id"].is<const char*>() && doc["timestamp"].is<uint32_t>()) {
        String target = "/queue/" + String(doc["timestamp"].as<uint32_t>()) + "-" + doc["id"].as<String>() + ".json";
        if (!LittleFS.rename("/pending.tmp", target)) return false;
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
      if (path.endsWith(".json")) result.emplace_back(path);
      file.close();
    }
    std::sort(result.begin(), result.end());
    return result;
  }
  bool push(const JsonDocument& event) {
    if (files().size() >= h6::MaxQueue || LittleFS.totalBytes() - LittleFS.usedBytes() < 8192) return false;
    if (LittleFS.exists("/pending.tmp")) return false; // Preserve a failed write for boot recovery.
    File file = LittleFS.open("/pending.tmp", "w");
    if (!file) return false;
    const size_t bytes = serializeJson(event, file); file.flush(); file.close();
    if (bytes != measureJson(event)) return false;
    String target = "/queue/" + String(event["timestamp"].as<uint32_t>()) + "-" + event["id"].as<String>() + ".json";
    return LittleFS.rename("/pending.tmp", target);
  }
  std::vector<String> batch(JsonArray output) {
    std::vector<String> paths;
    for (const auto& path : files()) {
      JsonDocument event;
      File file = LittleFS.open(path, "r");
      auto error = deserializeJson(event, file); file.close();
      if (error || !event["id"].is<const char*>()) {
        LittleFS.rename(path, path + ".bad");
        Serial.println("Queue corruption: file quarantined; inspect storage.");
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

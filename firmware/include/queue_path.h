#pragma once
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <string>

namespace h6 {
// 8 hex timestamp + separator + 22 base64url characters = 31 bytes.
// Preserve all 128 ID bits, even on existing LittleFS images with name_max=32.
inline std::string queueName(uint32_t timestamp, const std::string& id) {
  if (id.size() != 32) return {};
  uint8_t bytes[16] = {};
  for (size_t i = 0; i < id.size(); ++i) {
    const char c = id[i];
    const int n = c >= '0' && c <= '9' ? c - '0' :
                  c >= 'a' && c <= 'f' ? c - 'a' + 10 :
                  c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
    if (n < 0) return {};
    bytes[i / 2] = uint8_t((bytes[i / 2] << 4) | n);
  }
  char prefix[10];
  snprintf(prefix, sizeof(prefix), "%08lx-", static_cast<unsigned long>(timestamp));
  std::string result(prefix);
  constexpr char alphabet[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
  uint32_t bits = 0;
  unsigned count = 0;
  for (uint8_t byte : bytes) {
    bits = (bits << 8) | byte; count += 8;
    while (count >= 6) { count -= 6; result += alphabet[(bits >> count) & 63]; }
  }
  if (count) result += alphabet[(bits << (6 - count)) & 63];
  return result;
}

inline bool queueFile(const std::string& name) {
  if (name.size() > 5 && name.compare(name.size() - 5, 5, ".json") == 0) return true;
  if (name.size() != 31 || name[8] != '-') return false;
  for (size_t i = 0; i < 8; ++i)
    if (!((name[i] >= '0' && name[i] <= '9') || (name[i] >= 'a' && name[i] <= 'f'))) return false;
  return name.find_first_not_of("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_", 9) == std::string::npos;
}

inline uint32_t queueTimestamp(const std::string& path) {
  const std::string name = path.substr(path.find_last_of('/') + 1);
  const int base = name.size() == 31 && name[8] == '-' ? 16 : 10;
  return static_cast<uint32_t>(strtoul(name.c_str(), nullptr, base));
}
}

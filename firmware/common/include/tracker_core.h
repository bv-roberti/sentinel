#pragma once
#include <cmath>
#include <cstdint>

namespace h6 {
constexpr uint32_t MovingMs = 10000;
constexpr uint32_t StationaryMs = 300000;
constexpr uint32_t MotionHoldMs = 60000;
constexpr uint32_t MaxQueue = 2048;
inline bool due(uint32_t now, uint32_t last, uint32_t interval) { return uint32_t(now - last) >= interval; }
inline double meters(double aLat, double aLon, double bLat, double bLon) {
  constexpr double r = 0.017453292519943295;
  const double dLat = (bLat - aLat) * r, dLon = (bLon - aLon) * r;
  const double h = std::pow(std::sin(dLat / 2), 2) + std::cos(aLat * r) * std::cos(bLat * r) * std::pow(std::sin(dLon / 2), 2);
  return 12742000 * std::asin(std::sqrt(h > 1 ? 1 : h));
}
inline bool outside(double lat, double lon, double centerLat, double centerLon, double radius, double accuracy) {
  return accuracy <= 100 && meters(lat, lon, centerLat, centerLon) > radius + accuracy;
}
struct Motion {
  uint32_t lastMotion = 0;
  bool everMoved = false;
  void observe(float speed, uint32_t now, bool accelerometer = false) {
    if (speed >= 3 || accelerometer) { lastMotion = now; everMoved = true; }
  }
  uint32_t interval(uint32_t now) const {
    return everMoved && uint32_t(now - lastMotion) < MotionHoldMs ? MovingMs : StationaryMs;
  }
};
// Extension seam: connect a debounced accelerometer interrupt here in a future board revision.
struct MotionSensor { virtual bool triggered() = 0; virtual ~MotionSensor() = default; };
struct NoMotionSensor : MotionSensor { bool triggered() override { return false; } };
// Sleep stays disabled until wake sources, modem power, and encrypted queue recovery are validated.
struct PowerPolicy { bool mayDeepSleep(bool armed, bool pending) const { (void)armed; (void)pending; return false; } };
}

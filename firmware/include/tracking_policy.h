#pragma once
#include "tracker_core.h"
namespace h6 {
// UTC expiry survives resets. An invalid clock never enables a live session.
inline uint32_t trackingInterval(const Motion& motion, uint32_t now, bool saver,
                                 int64_t utc, int64_t liveUntil, bool theft) {
  if (theft || (utc >= 1735689600 && liveUntil > utc && liveUntil - utc <= 3600)) return MovingMs;
  return saver ? 900000 : motion.interval(now);
}
}

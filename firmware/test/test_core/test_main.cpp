#include <unity.h>
#include "tracker_core.h"
#include "tracking_policy.h"
#include "queue_path.h"
void setUp() {}
void tearDown() {}
void timing() {
  h6::Motion m;
  TEST_ASSERT_EQUAL_UINT32(300000, m.interval(100));
  m.observe(4, 200);
  TEST_ASSERT_EQUAL_UINT32(10000, m.interval(201));
  TEST_ASSERT_EQUAL_UINT32(300000, m.interval(60200));
  TEST_ASSERT_TRUE(h6::due(5, UINT32_MAX - 5, 10));
}
void geofence() {
  TEST_ASSERT_FALSE(h6::outside(0, 0, 0, 0, 100, 10));
  TEST_ASSERT_TRUE(h6::outside(0, 0.01, 0, 0, 100, 10));
  TEST_ASSERT_FALSE(h6::outside(0, 0.01, 0, 0, 100, 101));
  TEST_ASSERT_FLOAT_WITHIN(2, 111195, static_cast<float>(h6::meters(0, 0, 0, 1)));
}
void future_motion_sensor() {
  h6::Motion m; m.observe(0, 20, true);
  TEST_ASSERT_EQUAL_UINT32(10000, m.interval(30));
}
void queue_names_fit_existing_filesystem() {
  auto name = h6::queueName(0x12345678, "00112233445566778899aabbccddeeff");
  TEST_ASSERT_EQUAL_STRING("12345678-ABEiM0RVZneImaq7zN3u_w", name.c_str());
  TEST_ASSERT_EQUAL_UINT32(31, name.size());
  TEST_ASSERT_TRUE(h6::queueFile(name));
  TEST_ASSERT_EQUAL_UINT32(0x12345678, h6::queueTimestamp("/queue/" + name));
  TEST_ASSERT_EQUAL_STRING("ffffffff-_____________________w", h6::queueName(UINT32_MAX, "ffffffffffffffffffffffffffffffff").c_str());
  TEST_ASSERT_NOT_EQUAL(h6::queueName(1, "00000000000000000000000000000000"), h6::queueName(1, "00000000000000000000000000000001"));
  TEST_ASSERT_TRUE(h6::queueName(1, "invalid").empty());
  TEST_ASSERT_TRUE(h6::queueName(1, "zzzzzzzzzzzzzzzzzzzzzzzzzzzzzzzz").empty());
}
void queue_legacy_order_and_quarantine() {
  TEST_ASSERT_TRUE(h6::queueFile("1760000000-00112233445566778899aabbccddeeff.json"));
  TEST_ASSERT_EQUAL_UINT32(1760000000, h6::queueTimestamp("/queue/1760000000-00112233445566778899aabbccddeeff.json"));
  auto name = h6::queueName(1760000001, "00112233445566778899aabbccddeeff");
  TEST_ASSERT_TRUE(h6::queueTimestamp(name) > 1760000000);
  TEST_ASSERT_FALSE(h6::queueFile("pending.tmp"));
  TEST_ASSERT_FALSE(h6::queueFile(name + ".bad"));
  TEST_ASSERT_FALSE(h6::queueFile("gggggggg-ABEiM0RVZneImaq7zN3u_w"));
}
void tracking_modes() {
  h6::Motion m;
  const int64_t utc = 1800000000;
  TEST_ASSERT_EQUAL_UINT32(900000, h6::trackingInterval(m, 100, true, utc, 0, false));
  TEST_ASSERT_EQUAL_UINT32(10000, h6::trackingInterval(m, 100, true, utc, utc + 900, false));
  TEST_ASSERT_EQUAL_UINT32(900000, h6::trackingInterval(m, 100, true, utc, utc, false));
  TEST_ASSERT_EQUAL_UINT32(900000, h6::trackingInterval(m, 100, true, 0, utc, false));
  TEST_ASSERT_EQUAL_UINT32(10000, h6::trackingInterval(m, 100, true, utc, 0, true));
  TEST_ASSERT_EQUAL_UINT32(300000, h6::trackingInterval(m, 100, false, utc, 0, false));
  m.observe(4, 100);
  TEST_ASSERT_EQUAL_UINT32(10000, h6::trackingInterval(m, 101, false, utc, 0, false));
}
int main() { UNITY_BEGIN(); RUN_TEST(tracking_modes); RUN_TEST(timing); RUN_TEST(geofence); RUN_TEST(future_motion_sensor); RUN_TEST(queue_names_fit_existing_filesystem); RUN_TEST(queue_legacy_order_and_quarantine); return UNITY_END(); }

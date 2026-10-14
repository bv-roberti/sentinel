#include <unity.h>
#include "tracker_core.h"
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
int main() { UNITY_BEGIN(); RUN_TEST(timing); RUN_TEST(geofence); RUN_TEST(future_motion_sensor); return UNITY_END(); }

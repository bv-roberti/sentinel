# Shared tracker logic

Hardware-independent C++11 headers used by the existing ESP32 application and intended for the Nordic port. `include/tracker_core.h` contains motion cadence, geofence math and the conservative sleep policy. `include/queue_path.h` preserves the deployed queue filename format and event IDs.

The original `firmware/include/` paths are compatibility wrappers. Implementations were relocated without behavioral changes. Run `pio test -e native` from `firmware/`; also build the ESP32 application after changes here.

Do not put Arduino, ESP-IDF, Zephyr, modem commands, filesystem drivers or credentials in this directory. Shared filename helpers do not implement durable storage, authenticated encryption or power-loss recovery.

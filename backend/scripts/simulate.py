"""Send simulated GPS positions through the real REST contract."""
import argparse
import json
import math
import os
import time
import urllib.request
import uuid

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://127.0.0.1:3001")
parser.add_argument("--device", default="h6")
parser.add_argument("--count", type=int, default=1)
parser.add_argument("--interval", type=float, default=10)
args = parser.parse_args()
token = os.environ.get("DEVICE_TOKEN")
if not token:
    if args.url == "http://127.0.0.1:3001":
        token = "local-device-token-0000000000000000"
    else:
        parser.error("Set DEVICE_TOKEN in your environment")
config_version = 0
for i in range(args.count):
    p = {"id": uuid.uuid4().hex, "timestamp": int(time.time()), "lat": 37.7694 + i * 0.0001,
         "lon": -122.4862 + math.sin(i / 4) * 0.0005, "speed_kph": 14, "battery_pct": 83, "accuracy_m": 8}
    request = urllib.request.Request(f"{args.url.rstrip('/')}/v1/devices/{args.device}/positions",
                                     data=json.dumps({"positions": [p], "gps_status": "fix", "battery_pct": 83,
                                                      "config_version": config_version}).encode(),
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.loads(response.read())
        config_version = result["config"]["version"]
        print(response.status, json.dumps(result))
    if i + 1 < args.count:
        time.sleep(args.interval)

"""Send credentials through USB serial without printing them. Install pyserial first."""
import argparse
import json
from pathlib import Path
import time

import serial

parser = argparse.ArgumentParser()
parser.add_argument("--port", required=True)
parser.add_argument("--file", required=True, help="Ignored provision-DEVICE.json from backend provisioning")
parser.add_argument("--host", required=True, help="API hostname only, no protocol or path")
parser.add_argument("--apn", required=True)
parser.add_argument("--ca", required=True, help="PEM trust anchor for the API certificate chain")
args = parser.parse_args()
payload = json.loads(Path(args.file).read_text())
payload.update(host=args.host, apn=args.apn, root_ca=Path(args.ca).read_text())
with serial.Serial(args.port, 115200, timeout=1) as port:
    print("Waiting for tracker provisioning prompt. Reset the board if needed.")
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if b"Awaiting provisioning" in port.readline():
            port.write(json.dumps(payload).encode() + b"\n")
            port.flush()
            print("Credentials sent. Check tracker startup; no secret was printed.")
            break
    else:
        raise SystemExit("No provisioning prompt received; see firmware README for rotation.")

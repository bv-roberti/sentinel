"""Provision/rotate a device. Secret is written to an ignored file, never stdout."""
import argparse
import hashlib
import json
import os
import re
import secrets
from pathlib import Path

import boto3

parser = argparse.ArgumentParser()
parser.add_argument("--table", required=True)
parser.add_argument("--device", required=True)
parser.add_argument("--owner-sub", required=True)
parser.add_argument("--rotate", action="store_true")
args = parser.parse_args()
if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.device):
    parser.error("Invalid device ID")
token = secrets.token_urlsafe(32)
out = Path(f"provision-{args.device}.json")
# Exclusive creation prevents silently overwriting the only copy of an existing token.
with out.open("x", encoding="utf-8") as file:
    os.chmod(out, 0o600)
    json.dump({"device_id": args.device, "token": token}, file)
try:
    table = boto3.resource("dynamodb").Table(args.table)
    digest = hashlib.sha256(token.encode()).hexdigest()
    if args.rotate:
        table.update_item(Key={"device_id": args.device},
                          UpdateExpression="SET token_hash=:t, enabled=:e",
                          ConditionExpression="attribute_exists(device_id) AND owner_sub=:o",
                          ExpressionAttributeValues={":t": digest, ":e": True, ":o": args.owner_sub})
    else:
        table.put_item(Item={"device_id": args.device, "owner_sub": args.owner_sub, "token_hash": digest,
                             "name": "HiKNiGHT H6", "enabled": True, "armed": False, "version": 0},
                       ConditionExpression="attribute_not_exists(device_id)")
except Exception:
    out.unlink()
    raise
print(f"Provisioned {args.device}. Credential saved to {out}; protect it and delete after serial provisioning.")

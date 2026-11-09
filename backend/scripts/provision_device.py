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
parser.add_argument("--owner-sub", help="Omit for a customer-claimable tag")
parser.add_argument("--rotate", action="store_true")
args = parser.parse_args()
if args.rotate and not args.owner_sub:
    parser.error("Rotation requires --owner-sub")
if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args.device):
    parser.error("Invalid device ID")
token = secrets.token_urlsafe(32)
claim = secrets.token_urlsafe(32) if not args.owner_sub else None
out = Path(f"provision-{args.device}.json")
# Exclusive creation prevents silently overwriting the only copy of an existing token.
with out.open("x", encoding="utf-8") as file:
    os.chmod(out, 0o600)
    json.dump({"device_id": args.device, "token": token}, file)
claim_out = Path(f"provision-{args.device}-claim.json")
claim_written = False
try:
    if claim:
        with claim_out.open("x", encoding="utf-8") as file:
            os.chmod(claim_out, 0o600)
            json.dump({"device_id": args.device, "claim_code": claim}, file)
            claim_written = True
    table = boto3.resource("dynamodb").Table(args.table)
    digest = hashlib.sha256(token.encode()).hexdigest()
    if args.rotate:
        table.update_item(Key={"device_id": args.device},
                          UpdateExpression="SET token_hash=:t, enabled=:e",
                          ConditionExpression="attribute_exists(device_id) AND owner_sub=:o",
                          ExpressionAttributeValues={":t": digest, ":e": True, ":o": args.owner_sub})
    else:
        ownership = {"owner_sub": args.owner_sub} if args.owner_sub else {"claim_hash": hashlib.sha256(claim.encode()).hexdigest()}
        table.put_item(Item={"device_id": args.device, **ownership, "token_hash": digest,
                             "name": "My tracker", "enabled": True, "armed": False, "version": 0},
                       ConditionExpression="attribute_not_exists(device_id)")
except Exception:
    out.unlink()
    if claim_written:
        claim_out.unlink()
    raise
print(f"Provisioned {args.device}. Credential saved to {out}; protect it and delete after serial provisioning.")
if claim:
    print(f"Customer setup code saved separately to {claim_out}; never include the device credential in customer packaging.")

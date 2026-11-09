"""Local-only in-memory AWS emulation with the real handler. Never deploy this file."""
import hashlib
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import boto3
from moto import mock_aws

from app.handler import handler, table


class Server(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.respond(204, "")

    def respond(self, status, payload):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        origin = self.headers.get("Origin", "")
        if origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "authorization,content-type")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,OPTIONS")
        self.end_headers()
        self.wfile.write(payload.encode())

    def request(self):
        parsed = urlparse(self.path)
        event = {"rawPath": parsed.path, "headers": dict(self.headers),
                 "body": self.rfile.read(int(self.headers.get("Content-Length", 0))).decode(),
                 "queryStringParameters": {k: v[0] for k, v in parse_qs(parsed.query).items()},
                 "requestContext": {"http": {"method": self.command}}}
        if self.headers.get("Authorization") == "Bearer local-dashboard":
            event["requestContext"]["authorizer"] = {"jwt": {"claims": {"sub": "local-owner", "token_use": "access"}}}
        result = handler(event, None)
        self.respond(result["statusCode"], result["body"])

    do_GET = do_POST = do_PUT = request


if __name__ == "__main__":
    os.environ["AWS_DEFAULT_REGION"] = "us-west-2"
    with mock_aws():
        db = boto3.client("dynamodb")
        for name in ("devices", "positions", "alerts"):
            os.environ[name.upper() + "_TABLE"] = name
            keys = [{"AttributeName": "device_id", "KeyType": "HASH"}]
            if name != "devices":
                keys.append({"AttributeName": "sk", "KeyType": "RANGE"})
            attrs = [{"AttributeName": k["AttributeName"], "AttributeType": "S"} for k in keys]
            extra = {}
            if name == "devices":
                attrs.append({"AttributeName": "owner_sub", "AttributeType": "S"})
                extra["GlobalSecondaryIndexes"] = [{"IndexName": "owner-devices",
                    "KeySchema": [{"AttributeName": "owner_sub", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "KEYS_ONLY"}}]
            db.create_table(TableName=name, KeySchema=keys, AttributeDefinitions=attrs,
                            BillingMode="PAY_PER_REQUEST", **extra)
        table("devices").put_item(Item={"device_id": "h6", "owner_sub": "local-owner", "enabled": True,
                                        "name": "HiKNiGHT H6", "version": 0, "armed": False,
                                        "token_hash": hashlib.sha256(b"local-device-token-0000000000000000").hexdigest()})
        print("Local API: http://127.0.0.1:3001 (data resets on restart)")
        ThreadingHTTPServer(("127.0.0.1", 3001), Server).serve_forever()

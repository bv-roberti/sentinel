"""HTTP API v2 handler. No secret or location-bearing request bodies are logged."""
import base64
import hashlib
import hmac
import json
import logging
import math
import os
import re
import time
from decimal import Decimal

import boto3
from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import ClientError

LOG = logging.getLogger(__name__)
LOG.setLevel(logging.INFO)
RETENTION = 30 * 86400
ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SERIALIZER = TypeSerializer()


class ApiError(Exception):
    def __init__(self, status, message):
        self.status, self.message = status, message


def dynamo():
    return boto3.resource("dynamodb", endpoint_url=os.environ.get("DYNAMODB_ENDPOINT"))


def table(name):
    return dynamo().Table(os.environ[name.upper() + "_TABLE"])


def encode(value):
    return json.dumps(value, default=lambda v: float(v) if isinstance(v, Decimal) else str(v),
                      separators=(",", ":"), sort_keys=True)


def native(value):
    return json.loads(encode(value), parse_float=Decimal)


def wire(value):
    return {k: SERIALIZER.serialize(v) for k, v in native(value).items()}


def number(value, low, high, name, integer=False):
    if isinstance(value, bool) or not isinstance(value, (float, int, Decimal)):
        raise ApiError(400, f"Invalid {name}")
    if not math.isfinite(float(value)) or not low <= value <= high or (integer and int(value) != value):
        raise ApiError(400, f"Invalid {name}")
    return int(value) if integer else float(value)


def body(event):
    raw = event.get("body") or "{}"
    try:
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw, validate=True).decode()
        if len(raw) > 64000:
            raise ApiError(413, "Request too large")
        result = json.loads(raw)
        if not isinstance(result, dict):
            raise TypeError()
        return result
    except (ValueError, TypeError, UnicodeError):
        raise ApiError(400, "Invalid JSON object") from None


def public_config(device):
    return {"armed": device.get("armed", False), "geofence": device.get("geofence"),
            "tracking_mode": device.get("tracking_mode", "everyday"), "live_until": device.get("live_until", 0),
            "version": int(device.get("version", 0)), "armed_since": device.get("armed_since", 0)}


def contact_window(device):
    pending = device.get("reported_config_version", -1) < device.get("version", 0)
    return 1020 if device.get("tracking_policy_version", 0) >= 1 and (pending or device.get("tracking_mode") == "saver") else 420


def owner_for(event):
    claims = event.get("requestContext", {}).get("authorizer", {}).get("jwt", {}).get("claims", {})
    if not claims.get("sub") or claims.get("token_use") != "access":
        raise ApiError(401, "Dashboard access token required")
    return claims["sub"]


def device_name(value):
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 60 or any(ord(c) < 32 for c in value):
        raise ApiError(400, "Name must contain 1–60 characters")
    return value.strip()


def list_devices(event):
    owner = owner_for(event)
    args = {"IndexName": "owner-devices", "KeyConditionExpression": Key("owner_sub").eq(owner),
            "ProjectionExpression": "device_id"}
    items = []
    while True:
        page = table("devices").query(**args)
        for row in page["Items"]:
            # Recheck ownership against the base table: indexes are eventually consistent.
            device = table("devices").get_item(Key={"device_id": row["device_id"]}, ConsistentRead=True).get("Item")
            if device and device.get("owner_sub") == owner:
                items.append({k: device.get(k) for k in ("device_id", "name", "last_seen", "battery_pct")})
        if not page.get("LastEvaluatedKey"):
            break
        args["ExclusiveStartKey"] = page["LastEvaluatedKey"]
    return {"items": items}


def claim_device(event):
    owner = owner_for(event)
    data = body(event)
    device_id, code = data.get("device_id"), data.get("claim_code")
    name = device_name(data.get("name"))
    if not isinstance(device_id, str) or not ID.fullmatch(device_id) or not isinstance(code, str) or not 32 <= len(code) <= 128:
        raise ApiError(400, "Enter the tag ID and setup code from its packaging")
    try:
        table("devices").update_item(
            Key={"device_id": device_id},
            UpdateExpression="SET owner_sub=:o, #n=:n REMOVE claim_hash",
            ConditionExpression="attribute_exists(device_id) AND attribute_not_exists(owner_sub) AND claim_hash=:c AND enabled=:e",
            ExpressionAttributeNames={"#n": "name"},
            ExpressionAttributeValues={":o": owner, ":n": name, ":c": hashlib.sha256(code.encode()).hexdigest(), ":e": True})
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise ApiError(409, "Unable to add tracker. Check its setup code or whether it is already registered.") from None
        raise
    return {"device_id": device_id, "name": name}


def device_for(event, device_id, device_auth=False):
    if not ID.fullmatch(device_id):
        raise ApiError(400, "Invalid device ID")
    device = table("devices").get_item(Key={"device_id": device_id}, ConsistentRead=True).get("Item")
    if device_auth:
        headers = {k.lower(): v for k, v in event.get("headers", {}).items()}
        token = headers.get("authorization", "").removeprefix("Bearer ")
        digest = hashlib.sha256(token.encode()).hexdigest()
        if (not device or not device.get("enabled", False) or len(token) < 32
                or not hmac.compare_digest(digest, device.get("token_hash", ""))):
            raise ApiError(401, "Invalid device credentials")
    else:
        owner = owner_for(event)
        if not device or owner != device.get("owner_sub"):
            raise ApiError(404, "Device not found")
    return device


def distance(a, b):
    lat1, lat2 = math.radians(float(a["lat"])), math.radians(float(b["lat"]))
    dlat = lat2 - lat1
    dlon = math.radians(float(b["lon"]) - float(a["lon"]))
    term = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(min(1, term)))


def validate_position(p, now):
    if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not ID.fullmatch(p["id"]):
        raise ApiError(400, "Invalid position ID")
    return {"id": p["id"],
            "timestamp": number(p.get("timestamp"), 1, now + 120, "timestamp", True),
            "lat": number(p.get("lat"), -90, 90, "latitude"),
            "lon": number(p.get("lon"), -180, 180, "longitude"),
            "speed_kph": number(p.get("speed_kph", 0), 0, 300, "speed"),
            "battery_pct": number(p.get("battery_pct"), 0, 100, "battery"),
            "accuracy_m": number(p.get("accuracy_m", 50), 0, 10000, "accuracy")}


def alert_types(p, device, now):
    # Delayed uploads must not trigger alerts against a newly armed configuration.
    if (not device.get("armed") or p["timestamp"] < int(device.get("armed_since", now))
            or p["timestamp"] < int(device.get("config_changed_at", now))
            or p["accuracy_m"] > 100):
        return []
    kinds = []
    if p["speed_kph"] >= 3:
        kinds.append("motion")
    fence = device.get("geofence")
    if fence and distance(p, fence) > float(fence["radius_m"]) + p["accuracy_m"]:
        kinds.append("geofence")
    return kinds


def update_latest(device_id, p):
    order = f'{p["timestamp"]:010d}#{p["id"]}'
    try:
        table("devices").update_item(
            Key={"device_id": device_id},
            UpdateExpression="SET latest_position = :p, latest_order = :o",
            ConditionExpression="attribute_exists(device_id) AND (attribute_not_exists(latest_order) OR latest_order < :o)",
            ExpressionAttributeValues=native({":p": p, ":o": order}))
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise


def ingest(event, device_id, now):
    device = device_for(event, device_id, True)
    data = body(event)
    raw = data.get("positions")
    if not isinstance(raw, list) or len(raw) > 50:
        raise ApiError(400, "positions must be an array of at most 50 items")
    positions = [validate_position(p, now) for p in raw]
    if len({p["id"] for p in positions}) != len(positions):
        raise ApiError(400, "Duplicate IDs within batch")
    gps = data.get("gps_status", "unknown")
    if gps not in ("fix", "searching", "unknown"):
        raise ApiError(400, "Invalid GPS status")
    battery = number(data.get("battery_pct", positions[-1]["battery_pct"] if positions else 0), 0, 100, "battery")
    policy = number(data.get("tracking_policy_version", 0), 0, 1, "tracking policy", True)
    config_version = number(data.get("config_version", 0), 0, 2**31, "config_version", True)
    accepted, expired = [], []
    for p in positions:
        if p["timestamp"] < now - RETENTION:
            expired.append(p["id"])
            continue
        digest = hashlib.sha256(encode(p).encode()).hexdigest()
        sort_key = f'T#{p["timestamp"]:010d}#{p["id"]}'
        base = {"device_id": device_id, "expires_at": p["timestamp"] + RETENTION}
        marker = {**base, "sk": "D#" + p["id"], "digest": digest}
        row = {**base, **p, "sk": sort_key}
        writes = [{"Put": {"TableName": os.environ["POSITIONS_TABLE"], "Item": wire(item),
                           "ConditionExpression": "attribute_not_exists(sk)"}} for item in (marker, row)]
        writes.append({"ConditionCheck": {
            "TableName": os.environ["DEVICES_TABLE"], "Key": wire({"device_id": device_id}),
            "ConditionExpression": "#v=:v AND enabled=:e AND token_hash=:t",
            "ExpressionAttributeNames": {"#v": "version"},
            "ExpressionAttributeValues": wire({":v": device.get("version", 0), ":e": True, ":t": device["token_hash"]})}})
        kinds = alert_types(p, device, now)
        if kinds:
            # One deterministic alert per 5-minute window and configuration limits GPS alert storms.
            alert_key = f'T#{(p["timestamp"] // 300 * 300):010d}#{int(device.get("version", 0))}#{"-".join(kinds)}'
            alert = {**base, "sk": alert_key, "id": alert_key, "timestamp": p["timestamp"],
                     "types": kinds, "position": p, "received_at": now}
            # Unconditional deterministic put: retries cannot create multiple alerts.
            writes.append({"Put": {"TableName": os.environ["ALERTS_TABLE"], "Item": wire(alert)}})
        try:
            boto3.client("dynamodb", endpoint_url=os.environ.get("DYNAMODB_ENDPOINT")).transact_write_items(TransactItems=writes)
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "TransactionCanceledException":
                raise
            existing = table("positions").get_item(
                Key={"device_id": device_id, "sk": marker["sk"]}, ConsistentRead=True).get("Item")
            if not existing:
                raise  # throttling or transaction conflict: retry the whole batch safely
            if existing["digest"] != digest:
                raise ApiError(409, "Position ID already used with different data") from None
        # Retried after a crash between the transaction and this update, too.
        update_latest(device_id, p)
        accepted.append(p["id"])
    try:
        table("devices").update_item(
            Key={"device_id": device_id},
            UpdateExpression="SET last_seen = :now, gps_status = :gps, battery_pct = :battery, reported_config_version = :cv, tracking_policy_version = :policy",
            ConditionExpression="attribute_exists(device_id) AND (attribute_not_exists(last_seen) OR last_seen <= :now)",
            ExpressionAttributeValues=native({":now": now, ":gps": gps, ":battery": battery, ":cv": config_version, ":policy": policy}))
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
            raise
    # Fetch again so arm/disarm updates made during a long batch are returned.
    current = table("devices").get_item(Key={"device_id": device_id}, ConsistentRead=True)["Item"]
    return {"accepted": accepted, "expired": expired, "config": public_config(current), "server_time": now}


def history(event, device_id, kind, now):
    query = event.get("queryStringParameters") or {}
    try:
        start = max(int(query.get("start", now - 86400)), now - RETENTION)
        end = min(int(query.get("end", now)), now)
        limit = min(1000, max(1, int(query.get("limit", "500"))))
    except (ValueError, TypeError):
        raise ApiError(400, "Invalid query range") from None
    if start > end:
        raise ApiError(400, "start must not exceed end")
    key_start = start // 300 * 300 if kind == "alerts" else start
    args = {"KeyConditionExpression": Key("device_id").eq(device_id) & Key("sk").between(
        f"T#{key_start:010d}", f"T#{end:010d}#~"), "Limit": limit, "ScanIndexForward": kind == "positions"}
    if query.get("cursor"):
        try:
            cursor = json.loads(base64.urlsafe_b64decode(query["cursor"]).decode())
            if (set(cursor) != {"device_id", "sk"} or cursor["device_id"] != device_id
                    or not isinstance(cursor["sk"], str)
                    or not f"T#{key_start:010d}" <= cursor["sk"] <= f"T#{end:010d}#~"):
                raise ValueError()
            args["ExclusiveStartKey"] = cursor
        except (ValueError, TypeError, KeyError, UnicodeError):
            raise ApiError(400, "Invalid cursor") from None
    response = table(kind).query(**args)
    items = [{k: v for k, v in row.items() if k not in ("sk", "expires_at", "device_id")}
             for row in response["Items"] if start <= int(row["timestamp"]) <= end]
    key = response.get("LastEvaluatedKey")
    return {"items": items, "cursor": base64.urlsafe_b64encode(encode(key).encode()).decode() if key else None,
            "start": start, "end": end}


def configure(event, device, now):
    data = body(event)
    if not isinstance(data.get("armed"), bool):
        raise ApiError(400, "armed must be boolean")
    version = number(data.get("version"), 0, 2**31, "version", True)
    mode = data.get("tracking_mode", device.get("tracking_mode", "everyday"))
    if mode not in ("everyday", "saver"):
        raise ApiError(400, "Invalid tracking mode")
    live_until = int(device.get("live_until", 0))
    if "live_minutes" in data:
        minutes = number(data["live_minutes"], 0, 60, "live duration", True)
        if minutes not in (0, 15, 30, 60):
            raise ApiError(400, "Choose 15, 30 or 60 minutes")
        live_until = now + minutes * 60 if minutes else 0
    if (mode != device.get("tracking_mode", "everyday") or "live_minutes" in data) and device.get("tracking_policy_version", 0) < 1:
        raise ApiError(409, "This tracker needs a firmware update before changing tracking mode")
    fence = data.get("geofence")
    if fence is not None:
        if not isinstance(fence, dict):
            raise ApiError(400, "Invalid geofence")
        fence = {"lat": number(fence.get("lat"), -90, 90, "latitude"),
                 "lon": number(fence.get("lon"), -180, 180, "longitude"),
                 "radius_m": number(fence.get("radius_m"), 50, 50000, "radius"),
                 "name": device_name(fence.get("name", "Safe zone"))}
    values = {":a": data["armed"], ":g": fence, ":v": version + 1, ":old": version,
              ":mode": mode, ":live": live_until, ":owner": device["owner_sub"],
              ":now": now, ":since": now if data["armed"] and not device.get("armed") else device.get("armed_since", 0)}
    try:
        result = table("devices").update_item(
            Key={"device_id": device["device_id"]},
            UpdateExpression="SET armed=:a, geofence=:g, #v=:v, armed_since=:since, config_changed_at=:now, tracking_mode=:mode, live_until=:live",
            ConditionExpression="attribute_exists(device_id) AND #v=:old AND owner_sub=:owner",
            ExpressionAttributeNames={"#v": "version"}, ExpressionAttributeValues=native(values),
            ReturnValues="ALL_NEW")
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            raise ApiError(409, "Configuration changed; refresh and try again") from None
        raise
    return public_config(result["Attributes"])


def handler(event, context):
    try:
        now = int(time.time())
        path = event.get("rawPath", "").strip("/").split("/")
        method = event.get("requestContext", {}).get("http", {}).get("method", "")
        if path == ["v1", "devices"] and method == "GET":
            result = list_devices(event)
        elif path == ["v1", "devices", "claim"] and method == "POST":
            result = claim_device(event)
        elif len(path) == 4 and path[:2] == ["v1", "devices"]:
            device_id, action = path[2:]
            if action == "positions" and method == "POST":
                result = ingest(event, device_id, now)
            else:
                device = device_for(event, device_id)
                if method == "GET" and action == "status":
                    result = {"device_id": device_id, "name": device.get("name", "My tracker"),
                              "latest_position": device.get("latest_position"), "last_seen": device.get("last_seen"),
                              "battery_pct": device.get("battery_pct"), "gps_status": device.get("gps_status", "unknown"),
                              "online": now - int(device.get("last_seen", 0)) <= contact_window(device),
                              "config": public_config(device), "server_time": now,
                              "tracking_policy_version": device.get("tracking_policy_version", 0)}
                    result["reported_config_version"] = int(device.get("reported_config_version", -1))
                elif method == "GET" and action in ("positions", "alerts"):
                    result = history(event, device_id, action, now)
                elif method == "PUT" and action == "profile":
                    name = device_name(body(event).get("name"))
                    table("devices").update_item(Key={"device_id": device_id},
                        UpdateExpression="SET #n=:n", ConditionExpression="owner_sub=:o",
                        ExpressionAttributeNames={"#n": "name"},
                        ExpressionAttributeValues={":n": name, ":o": device["owner_sub"]})
                    result = {"device_id": device_id, "name": name}
                elif method == "PUT" and action == "config":
                    result = configure(event, device, now)
                else:
                    raise ApiError(404, "Route not found")
        else:
            raise ApiError(404, "Route not found")
        return {"statusCode": 200, "headers": {"content-type": "application/json", "cache-control": "no-store"},
                "body": encode(result)}
    except ApiError as exc:
        return {"statusCode": exc.status, "headers": {"content-type": "application/json", "cache-control": "no-store"},
                "body": encode({"error": exc.message})}
    except Exception:
        LOG.exception("Request failed (request_id=%s)", getattr(context, "aws_request_id", "local"))
        return {"statusCode": 503, "headers": {"content-type": "application/json", "retry-after": "5"},
                "body": '{"error":"Service temporarily unavailable; retry safely"}'}

import hashlib
import json
import time

import boto3
import pytest
from moto import mock_aws

from app.handler import RETENTION, handler, table

TOKEN = "test-device-token-with-at-least-32-characters"


@pytest.fixture(autouse=True)
def database(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-west-2")
    with mock_aws():
        db = boto3.client("dynamodb")
        for name in ("devices", "positions", "alerts"):
            monkeypatch.setenv(name.upper() + "_TABLE", name)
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
        table("devices").put_item(Item={"device_id": "h6", "owner_sub": "owner", "enabled": True,
                                        "token_hash": hashlib.sha256(TOKEN.encode()).hexdigest(),
                                        "armed": False, "version": 0})
        yield


def call(action="status", method="GET", data=None, owner="owner", token=TOKEN, query=None):
    return handler({"rawPath": f"/v1/devices/h6/{action}", "headers": {"authorization": f"Bearer {token}"},
                    "body": json.dumps(data or {}), "queryStringParameters": query,
                    "requestContext": {"http": {"method": method}, "authorizer": {"jwt": {
                        "claims": {"sub": owner, "token_use": "access"}}}}}, None)


def position(id="p1", offset=0):
    return {"id": id, "timestamp": int(time.time()) + offset, "lat": 37.77, "lon": -122.42,
            "speed_kph": 12, "battery_pct": 75, "accuracy_m": 10}


def upload(*positions):
    return call("positions", "POST", {"positions": list(positions), "gps_status": "fix", "battery_pct": 75})


def parsed(response):
    assert response["statusCode"] == 200, response
    return json.loads(response["body"])


def account(path="/v1/devices", method="GET", data=None, owner="owner", token_use="access"):
    return handler({"rawPath": path, "body": json.dumps(data or {}),
                    "requestContext": {"http": {"method": method}, "authorizer": {"jwt": {
                        "claims": {"sub": owner, "token_use": token_use}}}}}, None)


def test_claim_is_single_use_and_never_exposes_credentials():
    code = "test-claim-code-with-at-least-32-characters"
    table("devices").put_item(Item={"device_id": "tag", "enabled": True, "version": 0,
        "claim_hash": hashlib.sha256(code.encode()).hexdigest(), "token_hash": "private-digest"})
    payload = {"device_id": "tag", "claim_code": code, "name": "Travel bag"}
    assert account("/v1/devices/claim", "POST", payload, token_use="id")["statusCode"] == 401
    assert account("/v1/devices/claim", "POST", {**payload, "claim_code": "x" * 40})["statusCode"] == 409
    assert parsed(account("/v1/devices/claim", "POST", payload))["name"] == "Travel bag"
    assert account("/v1/devices/claim", "POST", payload, owner="other")["statusCode"] == 409
    assert "claim_hash" not in table("devices").get_item(Key={"device_id": "tag"})["Item"]
    items = parsed(account())["items"]
    assert {i["device_id"] for i in items} == {"h6", "tag"}
    assert "hash" not in json.dumps(items)
    assert parsed(account(owner="other"))["items"] == []
    assert account("/v1/devices/tag/status", owner="other")["statusCode"] == 404


def test_profile_ownership_and_name_validation():
    assert call("profile", "PUT", {"name": "My bike"}, owner="other")["statusCode"] == 404
    for name in ("", "   ", "x" * 61, 123, "bad\nname"):
        assert call("profile", "PUT", {"name": name})["statusCode"] == 400
    assert parsed(call("profile", "PUT", {"name": " My bike "}))["name"] == "My bike"
    assert parsed(call())["name"] == "My bike"


def test_tracking_requires_capability_and_live_session_preserves_base_mode(monkeypatch):
    now = int(time.time())
    monkeypatch.setattr("app.handler.time.time", lambda: now)
    config = {"armed": False, "version": 0, "geofence": None, "tracking_mode": "saver"}
    assert call("config", "PUT", config)["statusCode"] == 409
    parsed(call("positions", "POST", {"positions": [], "tracking_policy_version": 1}))
    saved = parsed(call("config", "PUT", {**config, "live_minutes": 15}))
    assert saved["live_until"] == now + 900
    assert saved["tracking_mode"] == "saver"
    assert parsed(call())["reported_config_version"] < saved["version"]
    # Editing a different setting cannot extend the session.
    saved = parsed(call("config", "PUT", {**saved, "geofence": {"name": "Home", "lat": 0, "lon": 0, "radius_m": 200}}))
    assert saved["live_until"] == now + 900
    assert saved["geofence"]["name"] == "Home"
    assert call("config", "PUT", {**saved, "live_minutes": 120})["statusCode"] == 400
    assert call("config", "PUT", {**saved, "tracking_mode": "invalid"})["statusCode"] == 400
    stopped = parsed(call("config", "PUT", {**saved, "live_minutes": 0}))
    assert stopped["live_until"] == 0 and stopped["tracking_mode"] == "saver"


def test_claim_cannot_take_an_existing_owned_device():
    assert account("/v1/devices/claim", "POST", {"device_id": "h6", "name": "Stolen", "claim_code": TOKEN})["statusCode"] == 409
    assert parsed(call())["device_id"] == "h6"


def test_saver_heartbeat_does_not_appear_offline_early():
    now = int(time.time())
    table("devices").update_item(Key={"device_id": "h6"},
        UpdateExpression="SET last_seen=:seen, tracking_mode=:m, tracking_policy_version=:p",
        ExpressionAttributeValues={":seen": now - 900, ":m": "saver", ":p": 1})
    assert parsed(call())["online"] is True
    table("devices").update_item(Key={"device_id": "h6"}, UpdateExpression="SET last_seen=:seen",
        ExpressionAttributeValues={":seen": now - 1100})
    assert parsed(call())["online"] is False


def test_vertical_slice_replay_and_monotonic_latest():
    p = position()
    assert parsed(upload(p))["accepted"] == ["p1"]
    assert parsed(upload(p))["accepted"] == ["p1"]
    parsed(upload(position("old", -60)))
    assert len(parsed(call("positions"))["items"]) == 2
    assert parsed(call())["latest_position"]["id"] == "p1"
    assert parsed(call())["online"] is True


def test_conflicting_id_is_rejected_even_with_changed_timestamp():
    p = position()
    parsed(upload(p))
    p["timestamp"] -= 20
    assert upload(p)["statusCode"] == 409


def test_ownership_and_device_auth_are_independent():
    assert call(owner="intruder")["statusCode"] == 404
    assert call("positions", "POST", {"positions": []}, token="wrong")["statusCode"] == 401
    assert call(owner="")["statusCode"] == 401


def test_expired_history_hidden_even_before_ttl_deletion_and_latest_retained():
    p = position(offset=-RETENTION - 10)
    table("positions").put_item(Item={"device_id": "h6", "sk": f'T#{p["timestamp"]:010d}#p1',
                                       "timestamp": p["timestamp"], "id": "p1"})
    table("devices").update_item(Key={"device_id": "h6"}, UpdateExpression="SET latest_position=:p",
                                   ExpressionAttributeValues={":p": {"id": "p1", "timestamp": p["timestamp"]}})
    assert parsed(call("positions", query={"start": "1"}))["items"] == []
    assert parsed(upload(p))["expired"] == ["p1"]
    assert parsed(call())["latest_position"]["id"] == "p1"


def test_alerts_and_configuration_conflicts():
    config = {"armed": True, "version": 0, "geofence": {"lat": 0, "lon": 0, "radius_m": 100}}
    assert parsed(call("config", "PUT", config))["version"] == 1
    assert call("config", "PUT", config)["statusCode"] == 409
    p = position()
    parsed(upload(p))
    parsed(upload(p))
    alerts = parsed(call("alerts"))["items"]
    assert len(alerts) == 1
    assert alerts[0]["types"] == ["motion", "geofence"]
    parsed(upload(position("delayed", -60)))
    assert len(parsed(call("alerts"))["items"]) == 1


def test_entire_batch_validated_before_writes():
    p = position("bad")
    p["lat"] = 999
    assert upload(position(), p)["statusCode"] == 400
    assert parsed(call("positions"))["items"] == []


@pytest.mark.parametrize("field,value", [("lat", True), ("lat", float("nan")), ("timestamp", 1.5),
                                         ("speed_kph", -1), ("battery_pct", 101), ("id", "../bad")])
def test_validation(field, value):
    p = position()
    p[field] = value
    assert upload(p)["statusCode"] == 400


def test_pagination():
    for i in range(3):
        parsed(upload(position(f"p{i}", -i)))
    query = {"start": str(int(time.time()) - 100), "end": str(int(time.time())), "limit": "2"}
    first = parsed(call("positions", query=query))
    assert len(first["items"]) == 2 and first["cursor"]
    second = parsed(call("positions", query={**query, "cursor": first["cursor"]}))
    assert len(second["items"]) == 1
    assert call("positions", query={"cursor": "bad"})["statusCode"] == 400


def test_heartbeat_without_fix():
    status = parsed(call("positions", "POST", {"positions": [], "gps_status": "searching", "battery_pct": 80}))
    assert status["accepted"] == []
    assert parsed(call())["gps_status"] == "searching"
    assert parsed(call())["latest_position"] is None


def test_replay_repairs_latest_after_interrupted_update(monkeypatch):
    import app.handler as api

    original = api.update_latest
    monkeypatch.setattr(api, "update_latest", lambda *_: (_ for _ in ()).throw(RuntimeError("interrupted")))
    p = position()
    assert upload(p)["statusCode"] == 503
    assert parsed(call())["latest_position"] is None
    monkeypatch.setattr(api, "update_latest", original)
    parsed(upload(p))
    assert parsed(call())["latest_position"]["id"] == p["id"]
    assert len(parsed(call("positions"))["items"]) == 1


def test_revoked_device_and_cross_device_cursor():
    table("devices").update_item(Key={"device_id": "h6"}, UpdateExpression="SET enabled=:e",
                                   ExpressionAttributeValues={":e": False})
    assert upload(position())["statusCode"] == 401
    import base64

    cursor = base64.urlsafe_b64encode(json.dumps({"device_id": "other", "sk": "T#1791676800#p"}).encode()).decode()
    assert call("positions", query={"cursor": cursor})["statusCode"] == 400


def test_config_acknowledgment_is_separate_from_cloud_setting():
    parsed(call("config", "PUT", {"armed": True, "version": 0, "geofence": None}))
    parsed(call("positions", "POST", {"positions": [], "config_version": 0}))
    assert parsed(call())["reported_config_version"] == 0
    parsed(call("positions", "POST", {"positions": [], "config_version": 1}))
    assert parsed(call())["reported_config_version"] == 1


def test_alert_query_preserves_events_inside_partial_five_minute_bucket():
    now = int(time.time())
    table("alerts").put_item(Item={"device_id": "h6", "sk": f'T#{now // 300 * 300:010d}#1',
                                    "timestamp": now, "id": "window", "types": ["motion"]})
    assert len(parsed(call("alerts", query={"start": str(now), "end": str(now)}))["items"]) == 1

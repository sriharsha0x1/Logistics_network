"""Extended edge-case and error-handling tests."""
import os
import sys
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
PASS = 0
FAIL = 0
ERRORS: list[str] = []


def check(name: str, condition: bool, detail: str = ""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  PASS  {name}")
    else:
        FAIL += 1
        msg = f"  FAIL  {name}" + (f" — {detail}" if detail else "")
        print(msg)
        ERRORS.append(msg)


print("\n=== Extended Tests ===\n")

# All 8 hubs disruption
ALL_HUBS = [
    "HUB_DELHI", "HUB_MUMBAI", "HUB_BANGALORE", "HUB_CHENNAI",
    "HUB_HYDERABAD", "HUB_KOLKATA", "HUB_PUNE", "HUB_AHMEDABAD",
]
for hub in ALL_HUBS:
    r = client.post("/api/disruptions/analyze", json={"hub_id": hub})
    check(f"disruption {hub}", r.status_code == 200 and len(r.json()["impacted_shipments"]) >= 0)

# All hub pair routes (sample)
for i, origin in enumerate(ALL_HUBS):
    dest = ALL_HUBS[(i + 3) % len(ALL_HUBS)]
    if origin == dest:
        continue
    r = client.post("/api/routes/recommend", json={
        "origin_hub_id": origin, "destination_hub_id": dest
    })
    ok = r.status_code == 200 and len(r.json().get("candidate_paths", [])) > 0
    check(f"route {origin}->{dest}", ok, r.text[:150] if not ok else "")

# Multiple shipment details
for sid in ["SHP-0001", "SHP-0030", "SHP-0060"]:
    r = client.get(f"/api/shipments/{sid}")
    check(f"shipment {sid}", r.status_code == 200 and len(r.json().get("route_path", [])) > 0)

# Search edge cases
r = client.get("/api/shipments/search", params={"q": "reliance"})
check("search case-insensitive", r.status_code == 200 and len(r.json()) > 0, str(r.json()))

r = client.get("/api/shipments/search", params={"q": "Pharma"})
check("search partial customer", r.status_code == 200)

# Network graph node types
r = client.get("/api/network")
labels = {n["label"] for n in r.json()["nodes"]}
for expected in ["Hub", "City", "Shipment", "Customer", "Carrier"]:
    check(f"network has {expected} nodes", expected in labels, str(labels))

# DB unreachable returns 503
print("\n--- Error handling (simulated DB failure) ---")
from app.services.graph_service import DatabaseError, _safe_run
from neo4j.exceptions import ServiceUnavailable

with patch("app.services.graph_service.run_query", side_effect=ServiceUnavailable("connection refused")):
    try:
        _safe_run("RETURN 1")
        check("safe_run raises DatabaseError", False, "no exception raised")
    except DatabaseError as e:
        check("safe_run raises DatabaseError", True)
        check("error has message", bool(e.message))

with patch("app.services.graph_service._safe_run", side_effect=DatabaseError("Unable to connect", "timeout")):
    r = client.get("/api/dashboard")
    check("dashboard 503 on DB error", r.status_code == 503, str(r.status_code))
    body = r.json()
    check("503 has error detail", "detail" in body)

# Invalid JSON body
r = client.post("/api/disruptions/analyze", content="not json", headers={"Content-Type": "application/json"})
check("invalid JSON returns 422", r.status_code == 422, str(r.status_code))

# Missing required field
r = client.post("/api/disruptions/analyze", json={})
check("missing hub_id returns 422", r.status_code == 422, str(r.status_code))

print(f"\n=== Extended: Passed {PASS}, Failed {FAIL} ===")
if ERRORS:
    for e in ERRORS:
        print(e)
    sys.exit(1)
sys.exit(0)

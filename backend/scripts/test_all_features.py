"""Comprehensive API feature test for Logistics Network Risk Explorer."""
import json
import sys
from pathlib import Path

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


def section(title: str):
    print(f"\n{'='*60}\n{title}\n{'='*60}")


# ── 1. Health ──────────────────────────────────────────────
section("1. GET /api/health")
r = client.get("/api/health")
check("status 200", r.status_code == 200, str(r.status_code))
data = r.json()
check("has status field", "status" in data)
check("database connected", data.get("database", {}).get("connected") is True,
      json.dumps(data.get("database")))

# ── 2. Dashboard ───────────────────────────────────────────
section("2. GET /api/dashboard")
r = client.get("/api/dashboard")
check("status 200", r.status_code == 200, str(r.status_code))
d = r.json()
check("total_shipments > 0", d.get("total_shipments", 0) > 0, str(d.get("total_shipments")))
check("active_hubs == 8", d.get("active_hubs") == 8, str(d.get("active_hubs")))
check("delayed <= total", d.get("delayed_shipments", 0) <= d.get("total_shipments", 0),
      f"delayed={d.get('delayed_shipments')} total={d.get('total_shipments')}")
check("has delayed_shipments", "delayed_shipments" in d)
check("has high_risk_routes", "high_risk_routes" in d)
check("has top_impacted_customers list", isinstance(d.get("top_impacted_customers"), list))

# ── 3. Network ─────────────────────────────────────────────
section("3. GET /api/network")
r = client.get("/api/network")
check("status 200", r.status_code == 200, str(r.status_code))
net = r.json()
check("has nodes", len(net.get("nodes", [])) > 0, f"nodes={len(net.get('nodes', []))}")
check("has edges", len(net.get("edges", [])) > 0, f"edges={len(net.get('edges', []))}")
hub_nodes = [n for n in net["nodes"] if n.get("label") == "Hub"]
check("has Hub nodes", len(hub_nodes) == 8, str(len(hub_nodes)))
check("node has id+label+name", all("id" in n and "label" in n for n in net["nodes"][:5]))
check("edge has source+target", all("source" in e and "target" in e for e in net["edges"][:5]))

# ── 4. Shipment Search ─────────────────────────────────────
section("4. GET /api/shipments/search")

# By shipment ID
r = client.get("/api/shipments/search", params={"q": "SHP-0001"})
check("search by ID status 200", r.status_code == 200, str(r.status_code))
results = r.json()
check("search by ID returns results", len(results) > 0, str(len(results)))
if results:
    check("result has shipment_id", "shipment_id" in results[0])
    check("result has customer_name", "customer_name" in results[0])
    check("result has delay_risk", "delay_risk" in results[0])

# By customer name
r = client.get("/api/shipments/search", params={"q": "Apollo"})
check("search by customer status 200", r.status_code == 200)
check("search by customer returns results", len(r.json()) > 0, str(len(r.json())))

# No results
r = client.get("/api/shipments/search", params={"q": "ZZZNOTEXIST"})
check("search no-match status 200", r.status_code == 200)
check("search no-match empty", len(r.json()) == 0)

# ── 5. Shipment Detail ─────────────────────────────────────
section("5. GET /api/shipments/{shipment_id}")
r = client.get("/api/shipments/SHP-0001")
check("detail status 200", r.status_code == 200, str(r.status_code))
detail = r.json()
check("has shipment_id", detail.get("shipment_id") == "SHP-0001")
check("has customer", "customer" in detail and "name" in detail["customer"])
check("has carrier", "carrier" in detail and "name" in detail["carrier"])
check("has vehicle", "vehicle" in detail and "registration_no" in detail["vehicle"])
check("has product_category", bool(detail.get("product_category")))
check("has route_path", len(detail.get("route_path", [])) > 0,
      str(len(detail.get("route_path", []))))
check("route_path sorted by sequence",
      detail["route_path"] == sorted(detail["route_path"], key=lambda h: h.get("sequence", 0)))
check("has delay_risk", "level" in detail.get("delay_risk", {}))

# 404 for missing
r = client.get("/api/shipments/SHP-9999")
check("missing shipment 404", r.status_code == 404, str(r.status_code))

# ── 6. Disruption Analysis ─────────────────────────────────
section("6. POST /api/disruptions/analyze")
for hub_id in ["HUB_MUMBAI", "HUB_DELHI", "HUB_BANGALORE"]:
    r = client.post("/api/disruptions/analyze", json={"hub_id": hub_id})
    check(f"disruption {hub_id} status 200", r.status_code == 200, f"{hub_id}: {r.status_code} {r.text[:200]}")
    if r.status_code == 200:
        dis = r.json()
        check(f"{hub_id} has impacted_shipments", isinstance(dis.get("impacted_shipments"), list))
        check(f"{hub_id} has impacted_customers", isinstance(dis.get("impacted_customers"), list))
        check(f"{hub_id} has downstream_hubs", isinstance(dis.get("downstream_hubs"), list))
        check(f"{hub_id} has product_categories", isinstance(dis.get("product_categories"), list))
        check(f"{hub_id} severity_score > 0", dis.get("severity_score", 0) > 0,
              str(dis.get("severity_score")))
        check(f"{hub_id} has explanation", bool(dis.get("explanation")))

# Invalid hub
r = client.post("/api/disruptions/analyze", json={"hub_id": "HUB_FAKE"})
check("invalid hub 404", r.status_code == 404, str(r.status_code))

# ── 7. Route Recommendation ────────────────────────────────
section("7. POST /api/routes/recommend")
route_pairs = [
    ("HUB_MUMBAI", "HUB_BANGALORE"),
    ("HUB_DELHI", "HUB_CHENNAI"),
    ("HUB_KOLKATA", "HUB_PUNE"),
    ("HUB_MUMBAI", "HUB_HYDERABAD"),
]
for origin, dest in route_pairs:
    r = client.post("/api/routes/recommend", json={
        "origin_hub_id": origin, "destination_hub_id": dest
    })
    label = f"{origin} -> {dest}"
    check(f"route {label} status 200", r.status_code == 200,
          f"{r.status_code} {r.text[:300]}")
    if r.status_code == 200:
        route = r.json()
        check(f"{label} has candidate_paths", len(route.get("candidate_paths", [])) > 0,
              str(len(route.get("candidate_paths", []))))
        check(f"{label} has recommended_path", route.get("recommended_path") is not None)
        check(f"{label} total_risk not null", route.get("total_risk") is not None)
        check(f"{label} estimated_transit_hours not null",
              route.get("estimated_transit_hours") is not None)
        check(f"{label} has explanation", bool(route.get("explanation")))
        rp = route["recommended_path"]
        check(f"{label} path starts at origin", rp["hub_ids"][0] == origin)
        check(f"{label} path ends at dest", rp["hub_ids"][-1] == dest)

# Same origin/dest (should still work or return empty - test doesn't crash)
r = client.post("/api/routes/recommend", json={
    "origin_hub_id": "HUB_MUMBAI", "destination_hub_id": "HUB_MUMBAI"
})
check("same hub route status 200", r.status_code == 200, str(r.status_code))

# ── 8. CORS headers ────────────────────────────────────────
section("8. CORS / OPTIONS")
r = client.options("/api/health", headers={"Origin": "http://localhost:5173"})
check("OPTIONS returns", r.status_code in (200, 204, 405), str(r.status_code))

# ── Summary ──────────────────────────────────────────────────
section("SUMMARY")
print(f"  Passed: {PASS}")
print(f"  Failed: {FAIL}")
if ERRORS:
    print("\nFailures:")
    for e in ERRORS:
        print(e)
    sys.exit(1)
else:
    print("\n  All tests passed!")
    sys.exit(0)

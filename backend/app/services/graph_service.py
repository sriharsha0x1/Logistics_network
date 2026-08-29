from typing import Any

from neo4j.exceptions import Neo4jError, ServiceUnavailable, AuthError

from app.db import run_query


class DatabaseError(Exception):
    def __init__(self, message: str, detail: str | None = None):
        super().__init__(message)
        self.message = message
        self.detail = detail


def _safe_run(query: str, parameters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    try:
        return run_query(query, parameters)
    except (ServiceUnavailable, AuthError) as exc:
        raise DatabaseError("Unable to connect to CognoDB", str(exc)) from exc
    except Neo4jError as exc:
        raise DatabaseError("Database query failed", str(exc)) from exc


def get_dashboard_stats() -> dict[str, Any]:
    stats_rows = _safe_run(
        """
        MATCH (s:Shipment)
        WITH count(s) AS total_shipments,
             sum(CASE WHEN s.status IN ['delayed', 'at_risk'] THEN 1 ELSE 0 END) AS delayed_shipments
        MATCH (h:Hub)
        WITH total_shipments, delayed_shipments, count(h) AS active_hubs
        MATCH (h1:Hub)-[c:CONNECTED_TO]->(h2:Hub)
        WITH total_shipments, active_hubs, delayed_shipments,
             count(DISTINCT c) AS hub_connections,
             avg(c.risk_score) AS avg_risk
        RETURN total_shipments, active_hubs, delayed_shipments,
               CASE WHEN avg_risk > 0.6 THEN toInteger(hub_connections * avg_risk) ELSE 0 END AS high_risk_routes
        """
    )
    stats = stats_rows[0] if stats_rows else {
        "total_shipments": 0,
        "active_hubs": 0,
        "delayed_shipments": 0,
        "high_risk_routes": 0,
    }

    customers = _safe_run(
        """
        MATCH (s:Shipment)-[:DESTINED_TO]->(c:Customer)
        WHERE s.status IN ['delayed', 'at_risk']
        RETURN c.customer_id AS customer_id, c.name AS name, count(s) AS impacted_count
        ORDER BY impacted_count DESC
        LIMIT 5
        """
    )

    return {
        "total_shipments": stats.get("total_shipments", 0),
        "active_hubs": stats.get("active_hubs", 0),
        "delayed_shipments": stats.get("delayed_shipments", 0),
        "high_risk_routes": stats.get("high_risk_routes", 0),
        "top_impacted_customers": customers,
    }


def get_network_graph() -> dict[str, Any]:
    nodes_rows = _safe_run(
        """
        MATCH (n)
        WHERE n:City OR n:Hub OR n:Warehouse OR n:Carrier OR n:Vehicle
           OR n:Shipment OR n:Customer OR n:ProductCategory
        RETURN DISTINCT
            coalesce(n.hub_id, n.city_id, n.warehouse_id, n.carrier_id,
                     n.vehicle_id, n.shipment_id, n.customer_id, n.category_id) AS id,
            labels(n)[0] AS label,
            coalesce(n.name, n.shipment_id, n.registration_no, n.category_name) AS name,
            coalesce(n.status, n.current_status, '') AS status,
            coalesce(n.risk_level, '') AS risk_level
        LIMIT 300
        """
    )

    edges_rows = _safe_run(
        """
        MATCH (a)-[r]->(b)
        WHERE (a:City OR a:Hub OR a:Warehouse OR a:Carrier OR a:Vehicle
               OR a:Shipment OR a:Customer OR a:ProductCategory)
          AND (b:City OR b:Hub OR b:Warehouse OR b:Carrier OR b:Vehicle
               OR b:Shipment OR b:Customer OR b:ProductCategory)
        RETURN
            coalesce(a.hub_id, a.city_id, a.warehouse_id, a.carrier_id,
                     a.vehicle_id, a.shipment_id, a.customer_id, a.category_id) AS source,
            coalesce(b.hub_id, b.city_id, b.warehouse_id, b.carrier_id,
                     b.vehicle_id, b.shipment_id, b.customer_id, b.category_id) AS target,
            type(r) AS type,
            coalesce(r.sequence, r.distance_km, 0) AS weight,
            coalesce(r.status, '') AS status,
            coalesce(r.risk_score, 0.0) AS risk_score
        LIMIT 500
        """
    )

    nodes = [
        {
            "id": row["id"],
            "label": row["label"],
            "name": row["name"],
            "status": row["status"],
            "risk_level": row["risk_level"],
        }
        for row in nodes_rows
        if row.get("id")
    ]

    edges = [
        {
            "id": f"{row['source']}-{row['type']}-{row['target']}",
            "source": row["source"],
            "target": row["target"],
            "type": row["type"],
            "weight": row["weight"],
            "status": row["status"],
            "risk_score": row["risk_score"],
        }
        for row in edges_rows
        if row.get("source") and row.get("target")
    ]

    return {"nodes": nodes, "edges": edges}


def search_shipments(query: str) -> list[dict[str, Any]]:
    rows = _safe_run(
        """
        MATCH (s:Shipment)-[:DESTINED_TO]->(c:Customer)
        MATCH (s)-[:ORIGINATES_AT]->(w:Warehouse)
        MATCH (s)-[:CARRIED_BY]->(carrier:Carrier)
        WHERE toLower(s.shipment_id) CONTAINS toLower($q)
           OR toLower(c.name) CONTAINS toLower($q)
        RETURN s.shipment_id AS shipment_id,
               s.status AS status,
               c.name AS customer_name,
               w.name AS origin,
               c.city AS destination,
               carrier.name AS carrier,
               s.delay_risk AS delay_risk
        ORDER BY s.shipment_id
        LIMIT 25
        """,
        {"q": query},
    )
    return rows


def get_shipment_detail(shipment_id: str) -> dict[str, Any] | None:
    rows = _safe_run(
        """
        MATCH (s:Shipment {shipment_id: $shipment_id})
        MATCH (s)-[:DESTINED_TO]->(c:Customer)
        MATCH (s)-[:CARRIED_BY]->(carrier:Carrier)
        MATCH (s)-[:ASSIGNED_TO]->(v:Vehicle)
        MATCH (s)-[:CONTAINS]->(pc:ProductCategory)
        OPTIONAL MATCH (s)-[:ORIGINATES_AT]->(w:Warehouse)
        OPTIONAL MATCH (s)-[mt:MOVES_THROUGH]->(h:Hub)
        WITH s, c, carrier, v, pc, w, collect({
            hub_id: h.hub_id,
            name: h.name,
            sequence: mt.sequence,
            eta: mt.eta,
            actual_arrival: mt.actual_arrival,
            status: mt.status
        }) AS hubs
        RETURN s.shipment_id AS shipment_id,
               s.status AS status,
               {customer_id: c.customer_id, name: c.name, city: c.city, segment: c.segment} AS customer,
               {carrier_id: carrier.carrier_id, name: carrier.name} AS carrier,
               {vehicle_id: v.vehicle_id, registration_no: v.registration_no,
                capacity_tons: v.capacity_tons, current_status: v.current_status} AS vehicle,
               pc.category_name AS product_category,
               hubs AS route_path,
               [hub IN hubs WHERE hub.status IN ['delayed', 'at_risk'] | hub] AS affected_hubs,
               {score: s.delay_risk_score, level: s.delay_risk, reason: s.delay_reason} AS delay_risk
        """,
        {"shipment_id": shipment_id},
    )
    if not rows:
        return None

    record = rows[0]
    route_path = sorted(record.get("route_path") or [], key=lambda h: h.get("sequence") or 0)
    record["route_path"] = route_path
    return record


def analyze_disruption(hub_id: str) -> dict[str, Any]:
    hub_rows = _safe_run(
        "MATCH (h:Hub {hub_id: $hub_id}) RETURN h.hub_id AS hub_id, h.name AS name",
        {"hub_id": hub_id},
    )
    if not hub_rows:
        raise DatabaseError(f"Hub not found: {hub_id}")

    hub = hub_rows[0]

    shipments = _safe_run(
        """
        MATCH (h:Hub {hub_id: $hub_id})<-[mt:MOVES_THROUGH]-(s:Shipment)
        MATCH (s)-[:DESTINED_TO]->(c:Customer)
        RETURN DISTINCT s.shipment_id AS shipment_id,
               s.status AS status,
               c.name AS customer_name,
               mt.status AS hub_leg_status
        ORDER BY s.shipment_id
        """,
        {"hub_id": hub_id},
    )

    downstream = _safe_run(
        """
        MATCH (h:Hub {hub_id: $hub_id})<-[mt1:MOVES_THROUGH]-(s:Shipment)-[mt2:MOVES_THROUGH]->(dh:Hub)
        WHERE dh.hub_id <> $hub_id AND mt2.sequence > mt1.sequence
        RETURN DISTINCT dh.hub_id AS hub_id, dh.name AS name, count(DISTINCT s) AS affected_shipments
        ORDER BY affected_shipments DESC
        """,
        {"hub_id": hub_id},
    )

  # Multi-hop: customers indirectly impacted through downstream hubs within 3 hops
    indirect_customers = _safe_run(
        """
        MATCH (disrupted:Hub {hub_id: $hub_id})<-[:MOVES_THROUGH]-(s:Shipment)-[:MOVES_THROUGH]->(mid:Hub)
        MATCH path = (mid)-[:CONNECTED_TO*1..3]->(downstream:Hub)
        MATCH (s)-[:MOVES_THROUGH]->(downstream)
        MATCH (s)-[:DESTINED_TO]->(c:Customer)
        WHERE mid.hub_id <> $hub_id
        RETURN DISTINCT c.customer_id AS customer_id,
               c.name AS name,
               c.segment AS segment,
               length(path) AS hops_from_disruption,
               count(DISTINCT s) AS shipment_count
        ORDER BY shipment_count DESC
        LIMIT 20
        """,
        {"hub_id": hub_id},
    )

    categories = _safe_run(
        """
        MATCH (h:Hub {hub_id: $hub_id})<-[:MOVES_THROUGH]-(s:Shipment)-[:CONTAINS]->(pc:ProductCategory)
        RETURN DISTINCT pc.category_name AS category_name, count(s) AS shipment_count
        ORDER BY shipment_count DESC
        """,
        {"hub_id": hub_id},
    )

    severity = min(100.0, len(shipments) * 8 + len(downstream) * 5 + len(indirect_customers) * 3)

    explanation = (
        f"Disruption at {hub['name']} ({hub_id}) affects {len(shipments)} shipments directly. "
        f"{len(downstream)} downstream hubs may experience cascading delays. "
        f"{len(indirect_customers)} customers are indirectly impacted through multi-hop hub connections "
        f"within 3 hops of the disruption point."
    )

    return {
        "hub_id": hub["hub_id"],
        "hub_name": hub["name"],
        "impacted_shipments": shipments,
        "impacted_customers": indirect_customers,
        "downstream_hubs": downstream,
        "product_categories": [c["category_name"] for c in categories],
        "severity_score": round(severity, 1),
        "explanation": explanation,
    }


def recommend_routes(origin_hub_id: str, destination_hub_id: str) -> dict[str, Any]:
    paths = _safe_run(
        """
        MATCH (origin:Hub {hub_id: $origin_hub_id}), (dest:Hub {hub_id: $destination_hub_id})
        MATCH path = (origin)-[:CONNECTED_TO*1..4]->(dest)
        WITH path,
             reduce(risk = 0.0, r IN relationships(path) | risk + r.risk_score) AS total_risk,
             reduce(hours = 0.0, r IN relationships(path) | hours + r.avg_transit_hours) AS total_hours,
             reduce(dist = 0.0, r IN relationships(path) | dist + r.distance_km) AS total_distance,
             [n IN nodes(path) | n.hub_id] AS hub_ids,
             [n IN nodes(path) | n.name] AS hub_names
        RETURN hub_ids, hub_names, total_risk, total_hours, total_distance,
               length(path) AS hops
        ORDER BY total_risk ASC, total_hours ASC
        LIMIT 10
        """,
        {"origin_hub_id": origin_hub_id, "destination_hub_id": destination_hub_id},
    )

    candidate_paths = [
        {
            "hub_ids": row["hub_ids"],
            "hub_names": row["hub_names"],
            "total_risk": round(row["total_risk"], 2),
            "total_hours": round(row["total_hours"], 1),
            "total_distance_km": round(row["total_distance"], 1),
            "hops": row["hops"],
        }
        for row in paths
    ]

    recommended = candidate_paths[0] if candidate_paths else None
    explanation = ""
    total_risk = None
    estimated_hours = None

    if recommended:
        total_risk = recommended["total_risk"]
        estimated_hours = recommended["total_hours"]
        explanation = (
            f"Recommended route {' → '.join(recommended['hub_names'])} "
            f"with aggregate risk score {total_risk} and estimated transit {estimated_hours}h. "
            f"This path minimizes combined hub-connection risk while keeping transit time competitive."
        )
    else:
        explanation = "No connected path found between the selected hubs within 4 hops."

    return {
        "origin_hub_id": origin_hub_id,
        "destination_hub_id": destination_hub_id,
        "candidate_paths": candidate_paths,
        "recommended_path": recommended,
        "total_risk": total_risk,
        "estimated_transit_hours": estimated_hours,
        "explanation": explanation,
    }

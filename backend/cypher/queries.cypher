// =============================================================================
// Logistics Network Risk Explorer — Reference Cypher Queries
// All queries use parameters ($param) — never string-concatenate user input.
// =============================================================================

// -----------------------------------------------------------------------------
// 1. Shipment Route Path
// Returns ordered hub legs for a shipment with ETA and status per leg.
// -----------------------------------------------------------------------------
// Params: $shipment_id
MATCH (s:Shipment {shipment_id: $shipment_id})-[mt:MOVES_THROUGH]->(h:Hub)
RETURN s.shipment_id AS shipment_id,
       h.hub_id AS hub_id,
       h.name AS hub_name,
       mt.sequence AS sequence,
       mt.eta AS eta,
       mt.actual_arrival AS actual_arrival,
       mt.status AS leg_status
ORDER BY mt.sequence;

// -----------------------------------------------------------------------------
// 2. Hub Disruption Impact — Multi-hop Traversal (2+ hops)
// Finds customers indirectly impacted when a hub is disrupted: shipments pass
// through the hub, continue to downstream hubs within 3 CONNECTED_TO hops.
// -----------------------------------------------------------------------------
// Params: $hub_id
MATCH (disrupted:Hub {hub_id: $hub_id})<-[:MOVES_THROUGH]-(s:Shipment)-[:MOVES_THROUGH]->(mid:Hub)
MATCH path = (mid)-[:CONNECTED_TO*1..3]->(downstream:Hub)
MATCH (s)-[:MOVES_THROUGH]->(downstream)
MATCH (s)-[:DESTINED_TO]->(c:Customer)
WHERE mid.hub_id <> $hub_id
RETURN DISTINCT c.customer_id, c.name, c.segment,
       length(path) AS hops_from_disruption,
       count(DISTINCT s) AS shipment_count
ORDER BY shipment_count DESC;

// -----------------------------------------------------------------------------
// 3. Alternate Path Recommendation (up to 4 hops)
// Ranks hub-to-hub paths by aggregate risk_score and transit time.
// -----------------------------------------------------------------------------
// Params: $origin_hub_id, $destination_hub_id
// NOTE (CognoDB): use relationships(path), not [rels:...*] binding, for reduce()
MATCH (origin:Hub {hub_id: $origin_hub_id}), (dest:Hub {hub_id: $destination_hub_id})
MATCH path = (origin)-[:CONNECTED_TO*1..4]->(dest)
WITH path,
     reduce(risk = 0.0, r IN relationships(path) | risk + r.risk_score) AS total_risk,
     reduce(hours = 0.0, r IN relationships(path) | hours + r.avg_transit_hours) AS total_hours,
     [n IN nodes(path) | n.name] AS hub_names
RETURN hub_names, total_risk, total_hours, length(path) AS hops
ORDER BY total_risk ASC, total_hours ASC
LIMIT 10;

// -----------------------------------------------------------------------------
// 4. Customer Impact Analysis
// Customers affected by delayed/at-risk shipments with product breakdown.
// -----------------------------------------------------------------------------
MATCH (s:Shipment)-[:DESTINED_TO]->(c:Customer)
WHERE s.status IN ['delayed', 'at_risk']
MATCH (s)-[:CONTAINS]->(pc:ProductCategory)
RETURN c.name AS customer, c.segment AS segment,
       pc.category_name AS category,
       count(s) AS affected_shipments
ORDER BY affected_shipments DESC;

// -----------------------------------------------------------------------------
// 5. Awkward-for-Relational Query
// "Find customers indirectly impacted by a hub disruption through shipments that
//  pass through that hub and then continue to other downstream hubs within 3 hops."
//
// In SQL this requires recursive CTEs over shipment_legs × hub_connections ×
// shipment_legs again — multiple self-joins and depth tracking. In Cypher the
// variable-length path (mid)-[:CONNECTED_TO*1..3]->(downstream) expresses the
// graph traversal naturally.
// -----------------------------------------------------------------------------
// Params: $hub_id
MATCH (disrupted:Hub {hub_id: $hub_id})<-[leg1:MOVES_THROUGH]-(s:Shipment)
MATCH (s)-[leg2:MOVES_THROUGH]->(mid:Hub)
WHERE leg2.sequence > leg1.sequence
MATCH path = (mid)-[:CONNECTED_TO*1..3]->(downstream:Hub)
MATCH (s)-[leg3:MOVES_THROUGH]->(downstream)
WHERE leg3.sequence > leg2.sequence
MATCH (s)-[:DESTINED_TO]->(c:Customer)
RETURN DISTINCT
  disrupted.name AS disrupted_hub,
  mid.name AS intermediate_hub,
  downstream.name AS downstream_hub,
  c.name AS customer,
  c.segment AS segment,
  length(path) AS connection_hops,
  s.shipment_id AS shipment_id
ORDER BY connection_hops, customer;

// Schema constraints and indexes for Logistics Network Risk Explorer

CREATE CONSTRAINT city_id IF NOT EXISTS FOR (c:City) REQUIRE c.city_id IS UNIQUE;
CREATE CONSTRAINT hub_id IF NOT EXISTS FOR (h:Hub) REQUIRE h.hub_id IS UNIQUE;
CREATE CONSTRAINT warehouse_id IF NOT EXISTS FOR (w:Warehouse) REQUIRE w.warehouse_id IS UNIQUE;
CREATE CONSTRAINT carrier_id IF NOT EXISTS FOR (c:Carrier) REQUIRE c.carrier_id IS UNIQUE;
CREATE CONSTRAINT vehicle_id IF NOT EXISTS FOR (v:Vehicle) REQUIRE v.vehicle_id IS UNIQUE;
CREATE CONSTRAINT shipment_id IF NOT EXISTS FOR (s:Shipment) REQUIRE s.shipment_id IS UNIQUE;
CREATE CONSTRAINT customer_id IF NOT EXISTS FOR (c:Customer) REQUIRE c.customer_id IS UNIQUE;
CREATE CONSTRAINT category_id IF NOT EXISTS FOR (p:ProductCategory) REQUIRE p.category_id IS UNIQUE;

CREATE INDEX hub_name IF NOT EXISTS FOR (h:Hub) ON (h.name);
CREATE INDEX shipment_status IF NOT EXISTS FOR (s:Shipment) ON (s.status);
CREATE INDEX customer_name IF NOT EXISTS FOR (c:Customer) ON (c.name);

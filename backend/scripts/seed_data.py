#!/usr/bin/env python3
"""Seed realistic India logistics network data into CognoDB."""

import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load .env from backend directory
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

URI = os.getenv("COGNODB_URI", "")
USERNAME = os.getenv("COGNODB_USERNAME", "cognodb")
PASSWORD = os.getenv("COGNODB_PASSWORD", "")

CITIES = [
    ("CITY_DELHI", "Delhi", "North"),
    ("CITY_MUMBAI", "Mumbai", "West"),
    ("CITY_BANGALORE", "Bengaluru", "South"),
    ("CITY_CHENNAI", "Chennai", "South"),
    ("CITY_HYDERABAD", "Hyderabad", "South"),
    ("CITY_KOLKATA", "Kolkata", "East"),
    ("CITY_PUNE", "Pune", "West"),
    ("CITY_AHMEDABAD", "Ahmedabad", "West"),
]

HUBS = [
    ("HUB_DELHI", "Delhi Central Hub", "CITY_DELHI", 50000, "operational"),
    ("HUB_MUMBAI", "Mumbai Gateway Hub", "CITY_MUMBAI", 65000, "operational"),
    ("HUB_BANGALORE", "Bengaluru Tech Hub", "CITY_BANGALORE", 42000, "operational"),
    ("HUB_CHENNAI", "Chennai Port Hub", "CITY_CHENNAI", 38000, "operational"),
    ("HUB_HYDERABAD", "Hyderabad Pharma Hub", "CITY_HYDERABAD", 35000, "operational"),
    ("HUB_KOLKATA", "Kolkata Eastern Hub", "CITY_KOLKATA", 30000, "operational"),
    ("HUB_PUNE", "Pune Industrial Hub", "CITY_PUNE", 28000, "operational"),
    ("HUB_AHMEDABAD", "Ahmedabad Textile Hub", "CITY_AHMEDABAD", 32000, "operational"),
]

HUB_CONNECTIONS = [
    ("HUB_DELHI", "HUB_MUMBAI", 1400, 24, 0.35),
    ("HUB_DELHI", "HUB_KOLKATA", 1500, 28, 0.42),
    ("HUB_DELHI", "HUB_AHMEDABAD", 900, 16, 0.30),
    ("HUB_MUMBAI", "HUB_PUNE", 150, 3, 0.15),
    ("HUB_MUMBAI", "HUB_BANGALORE", 980, 18, 0.38),
    ("HUB_MUMBAI", "HUB_AHMEDABAD", 530, 10, 0.28),
    ("HUB_MUMBAI", "HUB_HYDERABAD", 710, 14, 0.33),
    ("HUB_BANGALORE", "HUB_CHENNAI", 350, 7, 0.22),
    ("HUB_BANGALORE", "HUB_HYDERABAD", 570, 11, 0.31),
    ("HUB_BANGALORE", "HUB_PUNE", 840, 15, 0.36),
    ("HUB_CHENNAI", "HUB_HYDERABAD", 630, 12, 0.29),
    ("HUB_CHENNAI", "HUB_KOLKATA", 1680, 30, 0.55),
    ("HUB_KOLKATA", "HUB_HYDERABAD", 1500, 27, 0.48),
    ("HUB_PUNE", "HUB_AHMEDABAD", 660, 12, 0.32),
    ("HUB_AHMEDABAD", "HUB_HYDERABAD", 930, 17, 0.40),
]

WAREHOUSES = [
    ("WH_DELHI_NORTH", "Delhi North Warehouse", "CITY_DELHI"),
    ("WH_MUMBAI_WEST", "Mumbai West Warehouse", "CITY_MUMBAI"),
    ("WH_BLR_SOUTH", "Bengaluru South Warehouse", "CITY_BANGALORE"),
    ("WH_CHENNAI_PORT", "Chennai Port Warehouse", "CITY_CHENNAI"),
]

CARRIERS = [
    ("CAR_TCI", "TCI Express"),
    ("CAR_BLUEDART", "BlueDart"),
    ("CAR_DELHIVERY", "Delhivery"),
    ("CAR_VRL", "VRL Logistics"),
    ("CAR_SHADOWFAX", "Shadowfax"),
]

VEHICLES = [
    ("VEH_001", "MH12AB1234", 12.0, "in_transit"),
    ("VEH_002", "DL01CD5678", 16.0, "in_transit"),
    ("VEH_003", "KA05EF9012", 10.0, "available"),
    ("VEH_004", "TN07GH3456", 14.0, "in_transit"),
    ("VEH_005", "TG08IJ7890", 18.0, "maintenance"),
    ("VEH_006", "WB19KL1234", 12.0, "in_transit"),
    ("VEH_007", "GJ01MN5678", 20.0, "in_transit"),
    ("VEH_008", "MH14OP9012", 8.0, "available"),
    ("VEH_009", "KA03QR3456", 15.0, "in_transit"),
    ("VEH_010", "DL10ST7890", 22.0, "in_transit"),
]

CUSTOMERS = [
    ("CUST_RELIANCE", "Reliance Retail", "Mumbai", "Retail Chain"),
    ("CUST_APOLLO", "Apollo Pharmacy", "Hyderabad", "Pharma Distributor"),
    ("CUST_CROMA", "Croma Electronics", "Bengaluru", "Electronics Store"),
    ("CUST_MARUTI", "Maruti Auto Parts", "Delhi", "Auto Parts Dealer"),
    ("CUST_DMART", "DMart FMCG", "Pune", "Retail Chain"),
    ("CUST_PANTALOONS", "Pantaloons Apparel", "Kolkata", "Apparel Retail"),
    ("CUST_BIGBASKET", "BigBasket", "Bengaluru", "Grocery Delivery"),
    ("CUST_TATA_MOTORS", "Tata Motors Spares", "Pune", "Auto Parts Dealer"),
    ("CUST_MEDPLUS", "MedPlus Health", "Chennai", "Pharma Distributor"),
    ("CUST_VIJAY_SALES", "Vijay Sales", "Mumbai", "Electronics Store"),
    ("CUST_MORE", "More Supermarket", "Hyderabad", "Retail Chain"),
    ("CUST_BATA", "Bata India", "Ahmedabad", "Apparel Retail"),
    ("CUST_HAVELLS", "Havells India", "Delhi", "Electronics Store"),
    ("CUST_MOTHER_DAIRY", "Mother Dairy", "Delhi", "FMCG Distributor"),
    ("CUST_MAHINDRA", "Mahindra Parts Hub", "Chennai", "Auto Parts Dealer"),
]

CATEGORIES = [
    ("CAT_PHARMA", "Pharma"),
    ("CAT_ELECTRONICS", "Electronics"),
    ("CAT_AUTO", "Auto Parts"),
    ("CAT_FMCG", "FMCG"),
    ("CAT_APPAREL", "Apparel"),
]

ROUTE_TEMPLATES = [
    ["HUB_DELHI", "HUB_AHMEDABAD", "HUB_MUMBAI"],
    ["HUB_MUMBAI", "HUB_PUNE", "HUB_BANGALORE"],
    ["HUB_MUMBAI", "HUB_HYDERABAD", "HUB_BANGALORE"],
    ["HUB_DELHI", "HUB_MUMBAI", "HUB_BANGALORE", "HUB_CHENNAI"],
    ["HUB_KOLKATA", "HUB_HYDERABAD", "HUB_BANGALORE"],
    ["HUB_CHENNAI", "HUB_BANGALORE", "HUB_PUNE"],
    ["HUB_AHMEDABAD", "HUB_MUMBAI", "HUB_HYDERABAD"],
    ["HUB_DELHI", "HUB_KOLKATA", "HUB_HYDERABAD"],
    ["HUB_MUMBAI", "HUB_BANGALORE"],
    ["HUB_PUNE", "HUB_AHMEDABAD", "HUB_HYDERABAD"],
    ["HUB_DELHI", "HUB_MUMBAI", "HUB_PUNE"],
    ["HUB_BANGALORE", "HUB_CHENNAI"],
    ["HUB_MUMBAI", "HUB_AHMEDABAD"],
    ["HUB_KOLKATA", "HUB_CHENNAI", "HUB_BANGALORE"],
    ["HUB_HYDERABAD", "HUB_BANGALORE", "HUB_CHENNAI"],
]

STATUSES = ["in_transit", "delivered", "delayed", "at_risk", "pending"]
LEG_STATUSES = ["on_time", "delayed", "at_risk", "completed"]


def seed(driver):
    with driver.session() as session:
        # Clear existing data
        session.run("MATCH (n) DETACH DELETE n")

        # Cities
        for city_id, name, region in CITIES:
            session.run(
                "CREATE (c:City {city_id: $city_id, name: $name, region: $region})",
                city_id=city_id, name=name, region=region,
            )

        # Hubs
        for hub_id, name, city_id, capacity, status in HUBS:
            session.run(
                """
                MATCH (city:City {city_id: $city_id})
                CREATE (h:Hub {hub_id: $hub_id, name: $name, capacity: $capacity, status: $status})
                CREATE (h)-[:LOCATED_IN]->(city)
                """,
                hub_id=hub_id, name=name, city_id=city_id, capacity=capacity, status=status,
            )

        # Hub connections (bidirectional)
        for origin, dest, dist, hours, risk in HUB_CONNECTIONS:
            session.run(
                """
                MATCH (a:Hub {hub_id: $origin}), (b:Hub {hub_id: $dest})
                MERGE (a)-[:CONNECTED_TO {distance_km: $dist, avg_transit_hours: $hours, risk_score: $risk}]->(b)
                MERGE (b)-[:CONNECTED_TO {distance_km: $dist, avg_transit_hours: $hours, risk_score: $risk}]->(a)
                """,
                origin=origin, dest=dest, dist=dist, hours=hours, risk=risk,
            )

        # Warehouses
        for wh_id, name, city_id in WAREHOUSES:
            session.run(
                """
                MATCH (city:City {city_id: $city_id})
                CREATE (w:Warehouse {warehouse_id: $wh_id, name: $name})
                CREATE (w)-[:LOCATED_IN]->(city)
                """,
                wh_id=wh_id, name=name, city_id=city_id,
            )

        # Carriers
        for carrier_id, name in CARRIERS:
            session.run(
                "CREATE (c:Carrier {carrier_id: $carrier_id, name: $name})",
                carrier_id=carrier_id, name=name,
            )

        # Vehicles
        for veh_id, reg, capacity, status in VEHICLES:
            session.run(
                """
                CREATE (v:Vehicle {
                    vehicle_id: $veh_id, registration_no: $reg,
                    capacity_tons: $capacity, current_status: $status
                })
                """,
                veh_id=veh_id, reg=reg, capacity=capacity, status=status,
            )

        # Customers
        for cust_id, name, city, segment in CUSTOMERS:
            session.run(
                """
                CREATE (c:Customer {
                    customer_id: $cust_id, name: $name, city: $city, segment: $segment
                })
                """,
                cust_id=cust_id, name=name, city=city, segment=segment,
            )

        # Product categories
        for cat_id, cat_name in CATEGORIES:
            session.run(
                "CREATE (p:ProductCategory {category_id: $cat_id, category_name: $cat_name})",
                cat_id=cat_id, cat_name=cat_name,
            )

        # Shipments (60 shipments)
        random.seed(42)
        base_date = datetime(2026, 8, 1)

        for i in range(1, 61):
            shipment_id = f"SHP-{i:04d}"
            route = random.choice(ROUTE_TEMPLATES)
            status = random.choices(
                STATUSES, weights=[40, 25, 15, 12, 8], k=1
            )[0]
            customer = random.choice(CUSTOMERS)
            carrier = random.choice(CARRIERS)
            vehicle = random.choice(VEHICLES)
            category = random.choice(CATEGORIES)
            warehouse = random.choice(WAREHOUSES)

            delay_score = round(random.uniform(0.1, 0.95), 2)
            if status in ("delayed", "at_risk"):
                delay_score = round(random.uniform(0.55, 0.95), 2)
            delay_risk = "high" if delay_score >= 0.75 else "medium" if delay_score >= 0.45 else "low"
            delay_reason = {
                "high": "Multiple hub delays on route",
                "medium": "Weather congestion at intermediate hub",
                "low": "On schedule with minor variance",
            }[delay_risk]

            session.run(
                """
                CREATE (s:Shipment {
                    shipment_id: $shipment_id,
                    status: $status,
                    delay_risk: $delay_risk,
                    delay_risk_score: $delay_score,
                    delay_reason: $delay_reason,
                    created_at: $created_at
                })
                """,
                shipment_id=shipment_id,
                status=status,
                delay_risk=delay_risk,
                delay_score=delay_score,
                delay_reason=delay_reason,
                created_at=(base_date + timedelta(days=random.randint(0, 25))).isoformat(),
            )

            session.run(
                """
                MATCH (s:Shipment {shipment_id: $shipment_id})
                MATCH (w:Warehouse {warehouse_id: $wh_id})
                MATCH (c:Customer {customer_id: $cust_id})
                MATCH (carrier:Carrier {carrier_id: $carrier_id})
                MATCH (v:Vehicle {vehicle_id: $veh_id})
                MATCH (pc:ProductCategory {category_id: $cat_id})
                MERGE (s)-[:ORIGINATES_AT]->(w)
                MERGE (s)-[:DESTINED_TO]->(c)
                MERGE (s)-[:CARRIED_BY]->(carrier)
                MERGE (s)-[:ASSIGNED_TO]->(v)
                MERGE (s)-[:CONTAINS]->(pc)
                """,
                shipment_id=shipment_id,
                wh_id=warehouse[0],
                cust_id=customer[0],
                carrier_id=carrier[0],
                veh_id=vehicle[0],
                cat_id=category[0],
            )

            for seq, hub_id in enumerate(route, start=1):
                leg_status = random.choice(LEG_STATUSES)
                if status == "delayed":
                    leg_status = random.choice(["delayed", "at_risk", "on_time"])
                eta = (base_date + timedelta(days=seq + random.randint(1, 5))).isoformat()
                actual = None
                if leg_status in ("completed", "delayed"):
                    actual = (base_date + timedelta(days=seq + random.randint(2, 7))).isoformat()

                session.run(
                    """
                    MATCH (s:Shipment {shipment_id: $shipment_id})
                    MATCH (h:Hub {hub_id: $hub_id})
                    MERGE (s)-[mt:MOVES_THROUGH {
                        sequence: $seq, eta: $eta, actual_arrival: $actual, status: $leg_status
                    }]->(h)
                    """,
                    shipment_id=shipment_id,
                    hub_id=hub_id,
                    seq=seq,
                    eta=eta,
                    actual=actual,
                    leg_status=leg_status,
                )

        # Schema constraints
        schema_path = Path(__file__).resolve().parents[1] / "cypher" / "schema.cypher"
        if schema_path.exists():
            for statement in schema_path.read_text(encoding="utf-8").split(";"):
                stmt = statement.strip()
                if stmt and not stmt.startswith("//"):
                    try:
                        session.run(stmt)
                    except Exception:
                        pass  # constraint may already exist

        counts = session.run(
            """
            MATCH (n)
            RETURN labels(n)[0] AS label, count(n) AS count
            ORDER BY label
            """
        )
        print("\n=== Seed complete ===")
        for record in counts:
            print(f"  {record['label']}: {record['count']}")


def main():
    if not URI or not PASSWORD:
        print("Error: Set COGNODB_URI and COGNODB_PASSWORD in backend/.env")
        sys.exit(1)

    driver = GraphDatabase.driver(URI, auth=(USERNAME, PASSWORD))
    try:
        driver.verify_connectivity()
        print(f"Connected to {URI}")
        seed(driver)
    finally:
        driver.close()


if __name__ == "__main__":
    main()

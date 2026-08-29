# Logistics Network Risk Explorer

A full-stack web application that models an India-wide logistics network as a graph and helps operations teams understand how hub disruptions cascade through shipments, routes, and customers.

> **One-liner:** When a hub goes down, see instantly who gets affected — shipments, routes, and customers — using the same kind of database that powers fraud detection, recommendations, and social networks.

**Stack:** FastAPI · CognoDB (openCypher/Bolt) · React · TypeScript · Tailwind CSS · React Flow

---

## The Problem (In Plain English)

Imagine you're running logistics across India. **Mumbai hub shuts down.** Within minutes you need to know:

- Which shipments are stuck or rerouting?
- Which hubs downstream will get overloaded next?
- Which customers — even in other cities — will miss their delivery?

That is not a spreadsheet question. It is a **"who is connected to whom, and how far does the ripple go?"** question.

```mermaid
flowchart LR
    subgraph disruption["When Mumbai Hub Goes Down"]
        HUB_MUMBAI["Mumbai Hub<br/>DISRUPTED"]
    end

    HUB_MUMBAI --> SHP1["Shipment SHP-0042"]
    HUB_MUMBAI --> SHP2["Shipment SHP-0018"]
    SHP1 --> HUB_PUNE["Pune Hub"]
    SHP2 --> HUB_BLR["Bengaluru Hub"]
    HUB_PUNE --> CUST1["Apollo Pharmacy"]
    HUB_BLR --> CUST2["Croma Electronics"]

    style HUB_MUMBAI fill:#fecaca,stroke:#dc2626
    style CUST1 fill:#fef3c7,stroke:#d97706
    style CUST2 fill:#fef3c7,stroke:#d97706
```

One broken node. Multiple paths. Customers affected **indirectly** — that is the hard part.

---

## Why a Graph Database?

### Think of it like Google Maps vs. an Excel sheet

| | Relational Database (SQL) | Graph Database (CognoDB) |
|---|---------------------------|---------------------------|
| **Mental model** | Rows and columns in tables | Nodes and connections on a map |
| **Best at** | "How many shipments are delayed?" | "If this hub fails, who gets hit next?" |
| **Multi-hop questions** | Recursive CTEs, many JOINs, hard to read | Follow connections naturally in one query |
| **Real-world fit** | Inventory counts, billing, reports | Supply chains, fraud rings, social networks, recommendations |

**Simple analogy:** SQL is great at counting packages in a warehouse. A graph DB is great at tracing **the journey of a package** — warehouse → hub → hub → customer — and asking *"what else breaks if we remove one stop?"*

### A question everyone understands

> *"Mumbai hub is down. Which customers are affected — including those connected through other hubs up to 3 stops away?"*

**How most teams would solve it in SQL**

```text
Step 1  JOIN shipments → shipment_legs → hubs          (find shipments at Mumbai)
Step 2  Recursive CTE over hub_connections           (find downstream hubs)
Step 3  JOIN back to shipment_legs again             (match continuing routes)
Step 4  JOIN customers                               (who receives those shipments)
Step 5  Track depth manually                          (count hops, avoid cycles)
        → 80+ lines, slow to change, easy to get wrong
```

**How we solve it in Cypher (this project)**

```cypher
// One readable graph traversal — parameters keep it safe
MATCH (disrupted:Hub {hub_id: $hub_id})<-[:MOVES_THROUGH]-(s:Shipment)
MATCH path = (mid:Hub)-[:CONNECTED_TO*1..3]->(downstream:Hub)
MATCH (s)-[:MOVES_THROUGH]->(downstream)
MATCH (s)-[:DESTINED_TO]->(c:Customer)
RETURN c.name AS customer, length(path) AS hops_away
ORDER BY hops_away
```

Same business question. **One pattern that mirrors how humans think about the network.**

### What we store as a graph

```mermaid
graph TB
    subgraph network["Logistics Network = Connected Map"]
        WH["Warehouse"] -->|ORIGINATES_AT| SHP["Shipment"]
        SHP -->|MOVES_THROUGH| H1["Hub A"]
        H1 -->|MOVES_THROUGH| H2["Hub B"]
        H1 -.->|CONNECTED_TO| H2
        SHP -->|DESTINED_TO| CUST["Customer"]
        SHP -->|CARRIED_BY| CAR["Carrier"]
    end
```

Each arrow is a real-world link. Queries **walk the map** instead of stitching tables together.

### Where graph DBs shine (and where they don't)

| Use graph when… | Stick with SQL when… |
|-----------------|---------------------|
| Relationships matter more than rows | You mostly aggregate flat reports |
| You need path finding ("best route", "shortest path") | CRUD on independent records |
| Impact spreads through connections (disruptions, fraud) | Strict ACID transactions on simple entities |
| Depth varies (2 hops today, 5 tomorrow) | Schema is stable and tabular |

**This project is a graph use case because:** shipments, hubs, routes, and customers form a **network**. The product features — disruption blast radius, alternate routes, indirect customer impact — are all **connection questions**.

### Tech stack choice

| Layer | Choice | Why |
|-------|--------|-----|
| Database | **CognoDB** (Neo4j-compatible, Bolt + openCypher) | Managed graph DB; official Python driver works out of the box |
| Backend | **FastAPI** | Thin API layer; Cypher lives in `graph_service.py` |
| Frontend | **React + React Flow** | Visual network explorer matches the graph mental model |

---

## Data Model

```mermaid
graph LR
    City -->|LOCATED_IN| Hub
    City -->|LOCATED_IN| Warehouse
    Hub -->|CONNECTED_TO| Hub
    Shipment -->|ORIGINATES_AT| Warehouse
    Shipment -->|DESTINED_TO| Customer
    Shipment -->|MOVES_THROUGH| Hub
    Shipment -->|CARRIED_BY| Carrier
    Shipment -->|ASSIGNED_TO| Vehicle
    Shipment -->|CONTAINS| ProductCategory
```

### Node Labels & Properties

| Label | Key Properties |
|-------|---------------|
| `City` | `city_id`, `name`, `region` |
| `Hub` | `hub_id`, `name`, `capacity`, `status` |
| `Warehouse` | `warehouse_id`, `name` |
| `Carrier` | `carrier_id`, `name` |
| `Vehicle` | `vehicle_id`, `registration_no`, `capacity_tons`, `current_status` |
| `Shipment` | `shipment_id`, `status`, `delay_risk`, `delay_risk_score`, `delay_reason` |
| `Customer` | `customer_id`, `name`, `city`, `segment` |
| `ProductCategory` | `category_id`, `category_name` |

### Relationship Types

| Relationship | From → To | Properties |
|-------------|-----------|------------|
| `LOCATED_IN` | Hub/Warehouse → City | — |
| `CONNECTED_TO` | Hub → Hub | `distance_km`, `avg_transit_hours`, `risk_score` |
| `ORIGINATES_AT` | Shipment → Warehouse | — |
| `DESTINED_TO` | Shipment → Customer | — |
| `MOVES_THROUGH` | Shipment → Hub | `sequence`, `eta`, `actual_arrival`, `status` |
| `CARRIED_BY` | Shipment → Carrier | — |
| `ASSIGNED_TO` | Shipment → Vehicle | — |
| `CONTAINS` | Shipment → ProductCategory | — |

---

## Main Cypher Queries Explained

Each feature maps to a business question, then a graph query. All queries use **parameterized** `$variables` (never string concatenation).

### 1. Shipment Route Path

| | |
|---|---|
| **Business question** | "Show me every stop this shipment makes, in order." |
| **Why graph?** | Route = a path through hub nodes linked by `MOVES_THROUGH`. |
| **API** | `GET /api/shipments/{shipment_id}` |

```cypher
MATCH (s:Shipment {shipment_id: $shipment_id})-[mt:MOVES_THROUGH]->(h:Hub)
RETURN h.name, mt.sequence, mt.eta, mt.status
ORDER BY mt.sequence
```

---

### 2. Hub Disruption Impact (Multi-hop)

| | |
|---|---|
| **Business question** | "Mumbai is down — which shipments, hubs, and customers are hit, including knock-on effects?" |
| **Why graph?** | Impact **propagates** along connections; needs 2+ hop traversal. |
| **API** | `POST /api/disruptions/analyze` |

```cypher
MATCH (h:Hub {hub_id: $hub_id})<-[:MOVES_THROUGH]-(s:Shipment)
MATCH (s)-[:MOVES_THROUGH]->(mid:Hub)-[:CONNECTED_TO*1..3]->(downstream:Hub)
MATCH (s)-[:DESTINED_TO]->(c:Customer)
RETURN DISTINCT c.name, count(s) AS affected_shipments
```

---

### 3. Route Recommendation

| | |
|---|---|
| **Business question** | "What's the safest way from Mumbai to Bengaluru, considering risk at each leg?" |
| **Why graph?** | Classic **shortest / lowest-risk path** over hub connections. |
| **API** | `POST /api/routes/recommend` |

```cypher
MATCH path = (origin:Hub {hub_id: $origin})-[:CONNECTED_TO*1..4]->(dest:Hub {hub_id: $dest})
WITH path, reduce(risk = 0.0, r IN relationships(path) | risk + r.risk_score) AS total_risk
RETURN [n IN nodes(path) | n.name] AS route, total_risk
ORDER BY total_risk ASC LIMIT 10
```

> **CognoDB note:** Use `relationships(path)` for aggregation — see [Challenges & Solutions](#challenges--solutions).

---

### 4. Customer Impact Analysis

| | |
|---|---|
| **Business question** | "Which customers have delayed shipments, and what products are affected?" |
| **Why graph?** | Simple hop: `Shipment → Customer` and `Shipment → ProductCategory`. |
| **API** | `GET /api/dashboard` (top impacted customers) |

---

### 5. The "Awkward in SQL" Query

| | |
|---|---|
| **Business question** | "Find customers **indirectly** hurt by a hub outage — shipments that pass the disrupted hub, continue to other hubs, within 3 connection hops." |
| **Why graph wins** | SQL needs recursive CTEs × multiple self-joins × leg ordering. Cypher reads like the scenario. |

```mermaid
sequenceDiagram
    participant D as Disrupted Hub
    participant S as Shipment
    participant M as Next Hub
    participant DH as Downstream Hub
    participant C as Customer

    S->>D: passes through (leg 1)
    S->>M: continues (leg 2)
    M->>DH: connected within 3 hops
    S->>DH: passes through (leg 3)
    S->>C: destined to
    Note over C: Indirectly impacted customer
```

```cypher
MATCH (disrupted:Hub {hub_id: $hub_id})<-[leg1:MOVES_THROUGH]-(s:Shipment)
MATCH (s)-[leg2:MOVES_THROUGH]->(mid:Hub)
WHERE leg2.sequence > leg1.sequence
MATCH path = (mid)-[:CONNECTED_TO*1..3]->(downstream:Hub)
MATCH (s)-[leg3:MOVES_THROUGH]->(downstream)
WHERE leg3.sequence > leg2.sequence
MATCH (s)-[:DESTINED_TO]->(c:Customer)
RETURN DISTINCT c.name, length(path) AS connection_hops
```

---

## Features

| Feature | Description |
|---------|-------------|
| **Dashboard** | Total shipments, active hubs, delayed count, high-risk routes, top impacted customers |
| **Network Explorer** | Interactive React Flow graph of the logistics network |
| **Shipment Search** | Search by ID or customer name with full route detail |
| **Disruption Analysis** | Simulate hub disruption with multi-hop impact propagation |
| **Route Recommendation** | Find safest hub-to-hub paths ranked by risk and transit time |

---

## Project Documentation (PDF)

**Complete interview + project guide (12 pages):**

📄 [`docs/Logistics-Network-Risk-Explorer-Complete-Guide.pdf`](docs/Logistics-Network-Risk-Explorer-Complete-Guide.pdf)

Includes: project overview, why graph DB, data model, architecture, all features & logic, Cypher queries, challenges & solutions, **20+ interview Q&A**, setup/deploy, submission checklist.

Regenerate anytime:
```bash
cd backend
python ../docs/generate_interview_pdf.py
```

---

### Prerequisites

- Python 3.11+
- Node.js 18+
- A [CognoDB](https://cognodb.io) free instance

### 1. Create CognoDB Instance

1. Sign up at [cognodb.io](https://cognodb.io)
2. Create a free instance
3. Copy the **Bolt+S URI** (e.g. `bolt+s://xxxxx.cognodb.com:7687`)
4. Note username (`cognodb`) and password

### 2. Backend Setup

```bash
cd logistics-network-risk-explorer/backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Activate (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your CognoDB credentials:
#   COGNODB_URI=bolt+s://your-instance.cognodb.com:7687
#   COGNODB_USERNAME=cognodb
#   COGNODB_PASSWORD=your_password

# Seed the database
python scripts/seed_data.py

# Start the API server
uvicorn app.main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### 3. Frontend Setup

```bash
cd logistics-network-risk-explorer/frontend

npm install
npm run dev
```

Open http://localhost:5173

The Vite dev server proxies `/api` requests to `http://localhost:8000`.

---

## Challenges & Solutions

During development and testing we hit several CognoDB- and query-specific issues. Documenting them here for interview discussion and future debugging.

### 1. Route Recommendation — `reduce()` on variable-length paths

**Hurdle:** Route Recommendation returned HTTP 503. Cypher failed with:
```text
reduce() requires a list, got *types.Path
```

**Cause:** The original query bound relationships in the pattern:
```cypher
MATCH path = (origin)-[rels:CONNECTED_TO*1..4]->(dest)
WITH path, rels, reduce(risk = 0.0, r IN rels | risk + r.risk_score) ...
```
CognoDB treats `rels` from a variable-length match as a `Path` type, not a list — unlike some Neo4j versions.

**Solution:** Use `relationships(path)` to extract the relationship list before aggregating:
```cypher
MATCH path = (origin)-[:CONNECTED_TO*1..4]->(dest)
WITH path,
     reduce(risk = 0.0, r IN relationships(path) | risk + r.risk_score) AS total_risk,
     reduce(hours = 0.0, r IN relationships(path) | hours + r.avg_transit_hours) AS total_hours,
     ...
RETURN ..., length(path) AS hops
```

---

### 2. Dashboard — inflated delayed shipment count

**Hurdle:** Dashboard showed **96 delayed shipments** when only **60** exist in the graph.

**Cause:** The stats query used `OPTIONAL MATCH (h:Hub)` in the same row as shipments, creating a cartesian product (60 shipments × 8 hubs). The `sum()` over delayed statuses counted each shipment once per hub.

**Solution:** Aggregate in separate stages — count shipments first, then count hubs:
```cypher
MATCH (s:Shipment)
WITH count(s) AS total_shipments,
     sum(CASE WHEN s.status IN ['delayed', 'at_risk'] THEN 1 ELSE 0 END) AS delayed_shipments
MATCH (h:Hub)
WITH total_shipments, delayed_shipments, count(h) AS active_hubs
...
```

---

### 3. Seed script — Cypher parameter name mismatch

**Hurdle:** `seed_data.py` failed mid-run with:
```text
parameter $cat_name not provided
```

**Cause:** Cypher used `$cat_name` but Python passed `category_name=cat_name`. The Neo4j driver maps kwargs to `$parameter` names exactly — they must match.

**Solution:** Align Python kwargs with Cypher parameter names:
```python
session.run(
    "CREATE (p:ProductCategory {category_id: $cat_id, category_name: $cat_name})",
    cat_id=cat_id, cat_name=cat_name,  # not category_name=
)
```

---

### 4. CognoDB Bolt URI format

**Hurdle:** Initial connection attempts needed the correct URI shape.

**Solution:** Use the full Bolt+S URI with port:
```text
bolt+s://db-xxxxx.bravo.databases.cognodb.com:7687
```
Store credentials in `backend/.env` (never commit). Username defaults to `cognodb`.

---

### 5. Downstream hub query — pattern comprehension in WHERE

**Hurdle:** Early disruption query used a list comprehension inside `WHERE` to compare leg sequences, which was fragile on CognoDB.

**Solution:** Simplified to explicit relationship aliases:
```cypher
MATCH (h:Hub {hub_id: $hub_id})<-[mt1:MOVES_THROUGH]-(s:Shipment)-[mt2:MOVES_THROUGH]->(dh:Hub)
WHERE dh.hub_id <> $hub_id AND mt2.sequence > mt1.sequence
```

---

### 6. Testing & validation

**Approach:** Added automated test scripts to catch regressions:
```bash
python scripts/test_all_features.py   # 91 API + UI contract tests
python scripts/test_extended.py       # 32 edge-case tests (all hubs, error handling)
```
All **123 tests pass** against live CognoDB after fixes.

---

## Testing

Run the full test suite against your configured CognoDB instance:

```bash
cd backend
.\venv\Scripts\activate        # Windows
python scripts/test_all_features.py
python scripts/test_extended.py
```

Tests cover: health, dashboard, network graph, shipment search/detail, disruption analysis (all 8 hubs), route recommendation (multiple pairs), 503 error handling, and input validation.

---

## Deployment

### Backend (Render / Railway / Fly.io)

1. Set root directory to `backend`
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Environment variables:
   - `COGNODB_URI`
   - `COGNODB_USERNAME`
   - `COGNODB_PASSWORD`
   - `CORS_ORIGINS=https://your-frontend-domain.vercel.app`

### Frontend (Vercel / Netlify)

1. Set root directory to `frontend`
2. Build command: `npm run build`
3. Output directory: `dist`
4. Environment variable:
   - `VITE_API_URL=https://your-backend-domain.onrender.com`

### Post-Deploy

Run the seed script against your production CognoDB instance:

```bash
COGNODB_URI=... COGNODB_PASSWORD=... python scripts/seed_data.py
```

---

### Backend (Render / Railway / Fly.io)

1. Set root directory to `backend`
2. Build command: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Environment variables:
   - `COGNODB_URI`
   - `COGNODB_USERNAME`
   - `COGNODB_PASSWORD`
   - `CORS_ORIGINS=https://your-frontend-domain.vercel.app`

### Frontend (Vercel / Netlify)

1. Set root directory to `frontend`
2. Build command: `npm run build`
3. Output directory: `dist`
4. Environment variable:
   - `VITE_API_URL=https://your-backend-domain.onrender.com`

### Post-Deploy

Run the seed script against your production CognoDB instance:

```bash
COGNODB_URI=... COGNODB_PASSWORD=... python scripts/seed_data.py
```

---

## Screenshots

| Screenshot | Description |
|-----------|-------------|
| ![Dashboard](docs/screenshots/dashboard.png) | Dashboard KPIs and impacted customers |
| ![Network Explorer](docs/screenshots/network-explorer.png) | Interactive network graph |
| ![Shipment Search](docs/screenshots/shipment-search.png) | Search and route detail |
| ![Disruption Analysis](docs/screenshots/disruption-analysis.png) | Hub disruption simulation |
| ![Route Recommendation](docs/screenshots/route-recommendation.png) | Alternate path ranking |

> Place actual screenshots in `docs/screenshots/` after running locally.

---

## Screen Recording

Record a 2–3 minute walkthrough demonstrating:

1. **Dashboard** — overview stats loading from CognoDB
2. **Network Explorer** — pan/zoom the graph visualization
3. **Shipment Search** — search `SHP-0001` or `Apollo`, view route path
4. **Disruption Analysis** — simulate disruption at `HUB_MUMBAI`, show impacted shipments and indirect customers
5. **Route Recommendation** — find best path from Mumbai to Bengaluru, explain why it's recommended

---

## Project Structure

```
logistics-network-risk-explorer/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── config.py            # Environment settings
│   │   ├── db.py                # Neo4j driver
│   │   ├── models.py            # Pydantic schemas
│   │   ├── routes/              # API endpoints
│   │   └── services/            # Business logic + Cypher
│   ├── cypher/
│   │   ├── schema.cypher        # Constraints & indexes
│   │   ├── seed.cypher          # Seed reference
│   │   └── queries.cypher       # Documented queries
│   ├── scripts/
│   │   ├── seed_data.py         # Seed 60 shipments
│   │   ├── clear_data.py        # Clear all data
│   │   ├── test_all_features.py # Full API test suite (91 tests)
│   │   └── test_extended.py     # Edge-case tests (32 tests)
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   └── src/
│       ├── api/client.ts        # API client
│       ├── components/          # UI components
│       └── pages/               # Route pages
├── docs/
│   ├── architecture.md
│   └── screenshots/
└── README.md
```

---

## License

MIT — built as a take-home assignment for Wexa AI.

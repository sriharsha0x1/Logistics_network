# Logistics Network Architecture

## Why Graph? (Quick Read)

Supply chain questions are **connection questions**. This app uses a graph database because features like disruption impact and route recommendation require walking relationships — not joining flat tables.

| Feature | Plain English | Graph pattern |
|---------|---------------|---------------|
| Disruption Analysis | "Who gets hurt if Mumbai fails?" | Multi-hop traversal from hub → shipments → downstream hubs → customers |
| Route Recommendation | "Safest path A to B?" | Variable-length path with risk scoring |
| Network Explorer | "Show me the whole map" | Nodes + edges returned directly from DB |

Full non-technical explanation with diagrams: [README — Why a Graph Database?](../README.md#why-a-graph-database)

---

## System Overview

```
│  React Frontend │ ◄────────────────► │  FastAPI Backend │ ◄──────────────────────► │   CognoDB   │
│  (Vite + TS)    │                    │  (Python)        │                          │  (Neo4j)    │
└─────────────────┘                    └──────────────────┘                          └─────────────┘
```

## Backend Layers

| Layer | Responsibility |
|-------|---------------|
| `routes/` | HTTP endpoints, request validation, error mapping |
| `services/graph_service.py` | Cypher query execution, business logic |
| `services/risk_service.py` | Risk scoring helpers |
| `db.py` | Neo4j driver lifecycle, session management |
| `config.py` | Environment variable loading |

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | App + DB connectivity check |
| GET | `/api/dashboard` | Summary statistics |
| GET | `/api/network` | Graph nodes/edges for visualization |
| GET | `/api/shipments/search?q=` | Search by ID or customer |
| GET | `/api/shipments/{id}` | Shipment route detail |
| POST | `/api/disruptions/analyze` | Hub disruption impact |
| POST | `/api/routes/recommend` | Alternate path recommendation |

## Frontend Pages

| Page | Component | Data Source |
|------|-----------|-------------|
| Dashboard | `Dashboard.tsx` | `/api/dashboard` |
| Network Explorer | `NetworkExplorer.tsx` + `NetworkGraph.tsx` | `/api/network` |
| Shipment Search | `ShipmentSearch.tsx` | `/api/shipments/*` |
| Disruption Analysis | `DisruptionAnalysis.tsx` | `/api/disruptions/analyze` |
| Route Recommendation | `RouteRecommendation.tsx` | `/api/routes/recommend` |

## Error Handling

- Backend catches `ServiceUnavailable` / `AuthError` and returns HTTP 503 with JSON `{ error, detail }`
- Frontend `ApiError` class surfaces errors to `ErrorState` component with retry button
- Global FastAPI exception handler catches unexpected errors

## Key Design Decisions

1. **Parameterized Cypher only** — all user input passed as `$parameters`
2. **Seed via Python script** — generates 60 realistic shipments programmatically
3. **React Flow for visualization** — hubs emphasized, other nodes grouped below
4. **No auth** — take-home scope; production would add API keys/JWT

## CognoDB Compatibility Notes

CognoDB is Neo4j-compatible over Bolt but has subtle Cypher differences we encountered:

| Issue | Neo4j-style pattern | CognoDB-safe pattern |
|-------|--------------------|-----------------------|
| Variable-length rel aggregation | `[rels:CONNECTED_TO*1..4]` then `reduce(..., r IN rels \| ...)` | `relationships(path)` inside `reduce()` |
| Parameter binding in Python | kwargs must match `$param` names exactly | `cat_name=` not `category_name=` |
| Multi-stage aggregation | `OPTIONAL MATCH` can inflate counts | Separate `MATCH`/`WITH` stages per entity type |

See [README — Challenges & Solutions](../README.md#challenges--solutions) for full write-up.

## Challenges Resolved (Summary)

1. **Route recommendation 503** — switched to `relationships(path)` for `reduce()` on path edges
2. **Dashboard wrong delayed count** — removed cartesian product in stats Cypher
3. **Seed script failure** — fixed Python/Cypher parameter name mismatch (`$cat_name`)
4. **Disruption downstream query** — replaced pattern comprehension with `mt1`/`mt2` sequence compare

Automated tests in `scripts/test_all_features.py` and `scripts/test_extended.py` validate all endpoints (123 tests).

from typing import Any

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    database: dict[str, Any]


class DashboardResponse(BaseModel):
    total_shipments: int
    active_hubs: int
    delayed_shipments: int
    high_risk_routes: int
    top_impacted_customers: list[dict[str, Any]]


class NetworkResponse(BaseModel):
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]


class ShipmentSearchResult(BaseModel):
    shipment_id: str
    status: str
    customer_name: str
    origin: str
    destination: str
    carrier: str
    delay_risk: str


class ShipmentDetailResponse(BaseModel):
    shipment_id: str
    status: str
    customer: dict[str, Any]
    carrier: dict[str, Any]
    vehicle: dict[str, Any]
    product_category: str
    route_path: list[dict[str, Any]]
    affected_hubs: list[dict[str, Any]]
    delay_risk: dict[str, Any]


class DisruptionRequest(BaseModel):
    hub_id: str = Field(..., examples=["HUB_DELHI"])


class DisruptionResponse(BaseModel):
    hub_id: str
    hub_name: str
    impacted_shipments: list[dict[str, Any]]
    impacted_customers: list[dict[str, Any]]
    downstream_hubs: list[dict[str, Any]]
    product_categories: list[str]
    severity_score: float
    explanation: str


class RouteRecommendRequest(BaseModel):
    origin_hub_id: str = Field(..., examples=["HUB_MUMBAI"])
    destination_hub_id: str = Field(..., examples=["HUB_BANGALORE"])


class RouteRecommendResponse(BaseModel):
    origin_hub_id: str
    destination_hub_id: str
    candidate_paths: list[dict[str, Any]]
    recommended_path: dict[str, Any] | None
    total_risk: float | None
    estimated_transit_hours: float | None
    explanation: str


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None

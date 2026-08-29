const API_BASE = import.meta.env.VITE_API_URL || '';

export class ApiError extends Error {
  status: number;
  detail: string | null;

  constructor(message: string, status: number, detail: string | null = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });

  if (!response.ok) {
    let detail: string | null = null;
    try {
      const body = await response.json();
      detail = body.detail?.detail || body.detail?.error || body.error || JSON.stringify(body);
    } catch {
      detail = response.statusText;
    }
    throw new ApiError(
      response.status === 503 ? 'Database unavailable' : 'Request failed',
      response.status,
      detail,
    );
  }

  return response.json();
}

export interface DashboardData {
  total_shipments: number;
  active_hubs: number;
  delayed_shipments: number;
  high_risk_routes: number;
  top_impacted_customers: Array<{
    customer_id: string;
    name: string;
    impacted_count: number;
  }>;
}

export interface NetworkData {
  nodes: Array<{
    id: string;
    label: string;
    name: string;
    status: string;
    risk_level: string;
  }>;
  edges: Array<{
    id: string;
    source: string;
    target: string;
    type: string;
    weight: number;
    status: string;
    risk_score: number;
  }>;
}

export interface ShipmentSearchResult {
  shipment_id: string;
  status: string;
  customer_name: string;
  origin: string;
  destination: string;
  carrier: string;
  delay_risk: string;
}

export interface ShipmentDetail {
  shipment_id: string;
  status: string;
  customer: { customer_id: string; name: string; city: string; segment: string };
  carrier: { carrier_id: string; name: string };
  vehicle: {
    vehicle_id: string;
    registration_no: string;
    capacity_tons: number;
    current_status: string;
  };
  product_category: string;
  route_path: Array<{
    hub_id: string;
    name: string;
    sequence: number;
    eta: string;
    actual_arrival: string | null;
    status: string;
  }>;
  affected_hubs: Array<{ hub_id: string; name: string; status: string }>;
  delay_risk: { score: number; level: string; reason: string };
}

export interface DisruptionResult {
  hub_id: string;
  hub_name: string;
  impacted_shipments: Array<{
    shipment_id: string;
    status: string;
    customer_name: string;
    hub_leg_status: string;
  }>;
  impacted_customers: Array<{
    customer_id: string;
    name: string;
    segment: string;
    hops_from_disruption: number;
    shipment_count: number;
  }>;
  downstream_hubs: Array<{
    hub_id: string;
    name: string;
    affected_shipments: number;
  }>;
  product_categories: string[];
  severity_score: number;
  explanation: string;
}

export interface RouteRecommendResult {
  origin_hub_id: string;
  destination_hub_id: string;
  candidate_paths: Array<{
    hub_ids: string[];
    hub_names: string[];
    total_risk: number;
    total_hours: number;
    total_distance_km: number;
    hops: number;
  }>;
  recommended_path: RouteRecommendResult['candidate_paths'][0] | null;
  total_risk: number | null;
  estimated_transit_hours: number | null;
  explanation: string;
}

export const api = {
  health: () => request<{ status: string; database: { connected: boolean } }>('/api/health'),
  dashboard: () => request<DashboardData>('/api/dashboard'),
  network: () => request<NetworkData>('/api/network'),
  searchShipments: (q: string) =>
    request<ShipmentSearchResult[]>(`/api/shipments/search?q=${encodeURIComponent(q)}`),
  getShipment: (id: string) => request<ShipmentDetail>(`/api/shipments/${encodeURIComponent(id)}`),
  analyzeDisruption: (hub_id: string) =>
    request<DisruptionResult>('/api/disruptions/analyze', {
      method: 'POST',
      body: JSON.stringify({ hub_id }),
    }),
  recommendRoute: (origin_hub_id: string, destination_hub_id: string) =>
    request<RouteRecommendResult>('/api/routes/recommend', {
      method: 'POST',
      body: JSON.stringify({ origin_hub_id, destination_hub_id }),
    }),
};

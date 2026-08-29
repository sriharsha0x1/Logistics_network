import { useState } from 'react';
import { api, ApiError, type ShipmentDetail, type ShipmentSearchResult } from '../api/client';
import LoadingState from '../components/LoadingState';
import ErrorState from '../components/ErrorState';
import EmptyState from '../components/EmptyState';

const riskBadge: Record<string, string> = {
  high: 'bg-red-100 text-red-800',
  medium: 'bg-amber-100 text-amber-800',
  low: 'bg-emerald-100 text-emerald-800',
};

const statusBadge: Record<string, string> = {
  delayed: 'bg-red-100 text-red-700',
  at_risk: 'bg-amber-100 text-amber-700',
  in_transit: 'bg-blue-100 text-blue-700',
  delivered: 'bg-emerald-100 text-emerald-700',
  pending: 'bg-slate-100 text-slate-700',
};

export default function ShipmentSearch() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<ShipmentSearchResult[]>([]);
  const [detail, setDetail] = useState<ShipmentDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searched, setSearched] = useState(false);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    setError(null);
    setDetail(null);
    setSearched(true);
    try {
      const data = await api.searchShipments(query.trim());
      setResults(data);
    } catch (err) {
      setResults([]);
      const msg =
        err instanceof ApiError ? err.detail || err.message : 'Search failed';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  const loadDetail = async (shipmentId: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getShipment(shipmentId);
      setDetail(data);
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail || err.message : 'Failed to load shipment';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-slate-900 mb-2">Shipment Search</h2>
      <p className="text-slate-500 mb-6">
        Search by shipment ID (e.g. SHP-0001) or customer name (e.g. Apollo).
      </p>

      <form onSubmit={handleSearch} className="flex gap-3 mb-6">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Enter shipment ID or customer name..."
          className="flex-1 px-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500 focus:border-transparent"
        />
        <button
          type="submit"
          disabled={loading}
          className="px-5 py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 disabled:opacity-50 transition-colors"
        >
          Search
        </button>
      </form>

      {loading && <LoadingState message="Searching shipments..." />}
      {error && <ErrorState message={error} onRetry={() => handleSearch({ preventDefault: () => {} } as React.FormEvent)} />}

      {!loading && !error && searched && results.length === 0 && (
        <EmptyState title="No shipments found" message={`No results for "${query}"`} />
      )}

      {results.length > 0 && !detail && (
        <div className="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-slate-50 text-left text-slate-500">
                <th className="px-4 py-3 font-medium">Shipment ID</th>
                <th className="px-4 py-3 font-medium">Customer</th>
                <th className="px-4 py-3 font-medium">Route</th>
                <th className="px-4 py-3 font-medium">Carrier</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {results.map((r) => (
                <tr
                  key={r.shipment_id}
                  onClick={() => loadDetail(r.shipment_id)}
                  className="hover:bg-brand-50 cursor-pointer"
                >
                  <td className="px-4 py-3 font-mono font-medium text-brand-700">
                    {r.shipment_id}
                  </td>
                  <td className="px-4 py-3">{r.customer_name}</td>
                  <td className="px-4 py-3 text-slate-500">
                    {r.origin} → {r.destination}
                  </td>
                  <td className="px-4 py-3">{r.carrier}</td>
                  <td className="px-4 py-3">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        statusBadge[r.status] || statusBadge.pending
                      }`}
                    >
                      {r.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                        riskBadge[r.delay_risk] || riskBadge.low
                      }`}
                    >
                      {r.delay_risk}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {detail && (
        <div className="space-y-4">
          <button
            onClick={() => setDetail(null)}
            className="text-sm text-brand-600 hover:text-brand-700 font-medium"
          >
            ← Back to results
          </button>

          <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6">
            <div className="flex flex-wrap items-start justify-between gap-4 mb-6">
              <div>
                <h3 className="text-xl font-bold text-slate-900">{detail.shipment_id}</h3>
                <p className="text-slate-500 text-sm mt-1">
                  {detail.customer.name} &middot; {detail.customer.segment}
                </p>
              </div>
              <span
                className={`px-3 py-1 rounded-full text-sm font-medium ${
                  statusBadge[detail.status] || statusBadge.pending
                }`}
              >
                {detail.status}
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
              <div className="bg-slate-50 rounded-lg p-4">
                <p className="text-xs text-slate-500 font-medium">Carrier</p>
                <p className="font-semibold mt-1">{detail.carrier.name}</p>
              </div>
              <div className="bg-slate-50 rounded-lg p-4">
                <p className="text-xs text-slate-500 font-medium">Vehicle</p>
                <p className="font-semibold mt-1">{detail.vehicle.registration_no}</p>
                <p className="text-xs text-slate-400">{detail.vehicle.current_status}</p>
              </div>
              <div className="bg-slate-50 rounded-lg p-4">
                <p className="text-xs text-slate-500 font-medium">Product</p>
                <p className="font-semibold mt-1">{detail.product_category}</p>
              </div>
            </div>

            <div className="mb-6">
              <h4 className="font-semibold text-slate-900 mb-3">Route Path</h4>
              <div className="flex flex-wrap items-center gap-2">
                {detail.route_path.map((hub, i) => (
                  <div key={hub.hub_id} className="flex items-center gap-2">
                    <div
                      className={`px-3 py-2 rounded-lg border text-sm ${
                        hub.status === 'delayed' || hub.status === 'at_risk'
                          ? 'border-amber-300 bg-amber-50'
                          : 'border-slate-200 bg-white'
                      }`}
                    >
                      <p className="font-medium">{hub.name}</p>
                      <p className="text-xs text-slate-400">Leg {hub.sequence}</p>
                    </div>
                    {i < detail.route_path.length - 1 && (
                      <span className="text-slate-300">→</span>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-slate-50 rounded-lg p-4">
              <p className="text-xs text-slate-500 font-medium">Delay Risk</p>
              <div className="flex items-center gap-3 mt-1">
                <span
                  className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                    riskBadge[detail.delay_risk.level] || riskBadge.low
                  }`}
                >
                  {detail.delay_risk.level} ({detail.delay_risk.score})
                </span>
                <span className="text-sm text-slate-600">{detail.delay_risk.reason}</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

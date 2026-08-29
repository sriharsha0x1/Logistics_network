import { useState } from 'react';
import { api, ApiError, type DisruptionResult } from '../api/client';
import LoadingState from '../components/LoadingState';
import ErrorState from '../components/ErrorState';

const HUBS = [
  { id: 'HUB_DELHI', name: 'Delhi Central Hub' },
  { id: 'HUB_MUMBAI', name: 'Mumbai Gateway Hub' },
  { id: 'HUB_BANGALORE', name: 'Bengaluru Tech Hub' },
  { id: 'HUB_CHENNAI', name: 'Chennai Port Hub' },
  { id: 'HUB_HYDERABAD', name: 'Hyderabad Pharma Hub' },
  { id: 'HUB_KOLKATA', name: 'Kolkata Eastern Hub' },
  { id: 'HUB_PUNE', name: 'Pune Industrial Hub' },
  { id: 'HUB_AHMEDABAD', name: 'Ahmedabad Textile Hub' },
];

function severityColor(score: number): string {
  if (score >= 70) return 'text-red-600 bg-red-50';
  if (score >= 40) return 'text-amber-600 bg-amber-50';
  return 'text-emerald-600 bg-emerald-50';
}

export default function DisruptionAnalysis() {
  const [hubId, setHubId] = useState('HUB_DELHI');
  const [result, setResult] = useState<DisruptionResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const analyze = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.analyzeDisruption(hubId);
      setResult(data);
    } catch (err) {
      setResult(null);
      const msg =
        err instanceof ApiError ? err.detail || err.message : 'Analysis failed';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-slate-900 mb-2">Disruption Impact Analysis</h2>
      <p className="text-slate-500 mb-6">
        Select a hub to simulate disruption and analyze cascading impact across shipments,
        downstream hubs, and customers using multi-hop graph traversal.
      </p>

      <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6 mb-6">
        <div className="flex flex-col sm:flex-row gap-4 items-end">
          <div className="flex-1">
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Disrupted Hub
            </label>
            <select
              value={hubId}
              onChange={(e) => setHubId(e.target.value)}
              className="w-full px-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              {HUBS.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name} ({h.id})
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={analyze}
            disabled={loading}
            className="px-6 py-2 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 disabled:opacity-50 transition-colors"
          >
            {loading ? 'Analyzing...' : 'Simulate Disruption'}
          </button>
        </div>
      </div>

      {loading && <LoadingState message="Running multi-hop impact analysis..." />}
      {error && <ErrorState message={error} onRetry={analyze} />}

      {result && !loading && (
        <div className="space-y-6">
          <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  Impact at {result.hub_name}
                </h3>
                <p className="text-sm text-slate-500 mt-1">{result.explanation}</p>
              </div>
              <div
                className={`px-4 py-2 rounded-lg font-bold text-lg ${severityColor(
                  result.severity_score,
                )}`}
              >
                Severity: {result.severity_score}/100
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-lg border border-slate-200 shadow-sm">
              <div className="px-5 py-4 border-b border-slate-100">
                <h4 className="font-semibold">
                  Impacted Shipments ({result.impacted_shipments.length})
                </h4>
              </div>
              <div className="max-h-64 overflow-y-auto">
                <table className="w-full text-sm">
                  <tbody className="divide-y divide-slate-100">
                    {result.impacted_shipments.map((s) => (
                      <tr key={s.shipment_id} className="hover:bg-slate-50">
                        <td className="px-5 py-2 font-mono text-brand-700">{s.shipment_id}</td>
                        <td className="px-5 py-2">{s.customer_name}</td>
                        <td className="px-5 py-2 text-slate-500">{s.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white rounded-lg border border-slate-200 shadow-sm">
              <div className="px-5 py-4 border-b border-slate-100">
                <h4 className="font-semibold">
                  Downstream Hubs ({result.downstream_hubs.length})
                </h4>
              </div>
              <div className="max-h-64 overflow-y-auto">
                <table className="w-full text-sm">
                  <tbody className="divide-y divide-slate-100">
                    {result.downstream_hubs.map((h) => (
                      <tr key={h.hub_id} className="hover:bg-slate-50">
                        <td className="px-5 py-2 font-medium">{h.name}</td>
                        <td className="px-5 py-2 text-slate-500">{h.affected_shipments} shipments</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white rounded-lg border border-slate-200 shadow-sm">
              <div className="px-5 py-4 border-b border-slate-100">
                <h4 className="font-semibold">
                  Indirectly Impacted Customers ({result.impacted_customers.length})
                </h4>
                <p className="text-xs text-slate-400 mt-0.5">
                  Multi-hop traversal within 3 hub connections
                </p>
              </div>
              <div className="max-h-64 overflow-y-auto">
                <table className="w-full text-sm">
                  <tbody className="divide-y divide-slate-100">
                    {result.impacted_customers.map((c) => (
                      <tr key={c.customer_id} className="hover:bg-slate-50">
                        <td className="px-5 py-2 font-medium">{c.name}</td>
                        <td className="px-5 py-2 text-slate-500">{c.segment}</td>
                        <td className="px-5 py-2 text-slate-400">{c.hops_from_disruption} hops</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-5">
              <h4 className="font-semibold mb-3">Affected Product Categories</h4>
              <div className="flex flex-wrap gap-2">
                {result.product_categories.map((cat) => (
                  <span
                    key={cat}
                    className="px-3 py-1 bg-slate-100 text-slate-700 rounded-full text-sm"
                  >
                    {cat}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

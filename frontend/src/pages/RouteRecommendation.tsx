import { useState } from 'react';
import { api, ApiError, type RouteRecommendResult } from '../api/client';
import LoadingState from '../components/LoadingState';
import ErrorState from '../components/ErrorState';
import EmptyState from '../components/EmptyState';

const HUBS = [
  { id: 'HUB_DELHI', name: 'Delhi' },
  { id: 'HUB_MUMBAI', name: 'Mumbai' },
  { id: 'HUB_BANGALORE', name: 'Bengaluru' },
  { id: 'HUB_CHENNAI', name: 'Chennai' },
  { id: 'HUB_HYDERABAD', name: 'Hyderabad' },
  { id: 'HUB_KOLKATA', name: 'Kolkata' },
  { id: 'HUB_PUNE', name: 'Pune' },
  { id: 'HUB_AHMEDABAD', name: 'Ahmedabad' },
];

export default function RouteRecommendation() {
  const [origin, setOrigin] = useState('HUB_MUMBAI');
  const [destination, setDestination] = useState('HUB_BANGALORE');
  const [result, setResult] = useState<RouteRecommendResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const recommend = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.recommendRoute(origin, destination);
      setResult(data);
    } catch (err) {
      setResult(null);
      const msg =
        err instanceof ApiError ? err.detail || err.message : 'Route analysis failed';
      setError(msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <h2 className="text-2xl font-bold text-slate-900 mb-2">Route Recommendation</h2>
      <p className="text-slate-500 mb-6">
        Find the safest hub-to-hub path ranked by aggregate risk score and transit time
        (up to 4 hops).
      </p>

      <div className="bg-white rounded-lg border border-slate-200 shadow-sm p-6 mb-6">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Origin Hub</label>
            <select
              value={origin}
              onChange={(e) => setOrigin(e.target.value)}
              className="w-full px-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              {HUBS.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Destination Hub
            </label>
            <select
              value={destination}
              onChange={(e) => setDestination(e.target.value)}
              className="w-full px-4 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              {HUBS.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={recommend}
            disabled={loading || origin === destination}
            className="px-6 py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 disabled:opacity-50 transition-colors"
          >
            {loading ? 'Analyzing...' : 'Find Best Route'}
          </button>
        </div>
      </div>

      {loading && <LoadingState message="Finding optimal paths..." />}
      {error && <ErrorState message={error} onRetry={recommend} />}

      {result && !loading && (
        <div className="space-y-6">
          {result.recommended_path ? (
            <div className="bg-emerald-50 border border-emerald-200 rounded-lg p-6">
              <h3 className="text-lg font-bold text-emerald-900 mb-2">Recommended Path</h3>
              <p className="text-emerald-800 font-medium text-lg mb-2">
                {result.recommended_path.hub_names.join(' → ')}
              </p>
              <div className="flex flex-wrap gap-4 text-sm text-emerald-700">
                <span>Risk Score: <strong>{result.total_risk}</strong></span>
                <span>Transit: <strong>{result.estimated_transit_hours}h</strong></span>
                <span>Distance: <strong>{result.recommended_path.total_distance_km} km</strong></span>
                <span>Hops: <strong>{result.recommended_path.hops}</strong></span>
              </div>
              <p className="text-sm text-emerald-600 mt-3">{result.explanation}</p>
            </div>
          ) : (
            <EmptyState
              title="No path found"
              message="No connected route exists between these hubs within 4 hops."
            />
          )}

          {result.candidate_paths.length > 0 && (
            <div className="bg-white rounded-lg border border-slate-200 shadow-sm overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-100">
                <h3 className="font-semibold text-slate-900">
                  All Candidate Paths ({result.candidate_paths.length})
                </h3>
              </div>
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-slate-50 text-left text-slate-500">
                    <th className="px-6 py-3 font-medium">#</th>
                    <th className="px-6 py-3 font-medium">Route</th>
                    <th className="px-6 py-3 font-medium">Risk</th>
                    <th className="px-6 py-3 font-medium">Hours</th>
                    <th className="px-6 py-3 font-medium">Distance</th>
                    <th className="px-6 py-3 font-medium">Hops</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {result.candidate_paths.map((path, i) => (
                    <tr
                      key={i}
                      className={i === 0 ? 'bg-emerald-50' : 'hover:bg-slate-50'}
                    >
                      <td className="px-6 py-3">{i + 1}</td>
                      <td className="px-6 py-3 font-medium">
                        {path.hub_names.join(' → ')}
                      </td>
                      <td className="px-6 py-3">{path.total_risk}</td>
                      <td className="px-6 py-3">{path.total_hours}h</td>
                      <td className="px-6 py-3">{path.total_distance_km} km</td>
                      <td className="px-6 py-3">{path.hops}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

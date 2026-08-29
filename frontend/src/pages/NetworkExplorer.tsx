import { useCallback, useEffect, useState } from 'react';
import { api, ApiError, type NetworkData } from '../api/client';
import NetworkGraph from '../components/NetworkGraph';
import LoadingState from '../components/LoadingState';
import ErrorState from '../components/ErrorState';

const LEGEND = [
  { label: 'Hub', color: '#2563eb' },
  { label: 'City', color: '#64748b' },
  { label: 'Warehouse', color: '#0891b2' },
  { label: 'Carrier', color: '#7c3aed' },
  { label: 'Vehicle', color: '#d97706' },
  { label: 'Shipment', color: '#059669' },
  { label: 'Customer', color: '#dc2626' },
  { label: 'ProductCategory', color: '#db2777' },
];

export default function NetworkExplorer() {
  const [data, setData] = useState<NetworkData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.network();
      setData(result);
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail || err.message : 'Failed to load network';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div>
      <h2 className="text-2xl font-bold text-slate-900 mb-2">Network Explorer</h2>
      <p className="text-slate-500 mb-6">
        Interactive graph of hubs, shipments, carriers, and their connections.
      </p>

      <div className="flex flex-wrap gap-3 mb-4">
        {LEGEND.map((item) => (
          <span key={item.label} className="inline-flex items-center gap-1.5 text-xs text-slate-600">
            <span
              className="w-3 h-3 rounded-sm"
              style={{ backgroundColor: item.color }}
            />
            {item.label}
          </span>
        ))}
      </div>

      {loading && <LoadingState message="Loading network graph..." />}
      {error && (
        <ErrorState title="Network unavailable" message={error} onRetry={load} />
      )}
      {data && !loading && !error && <NetworkGraph data={data} />}
    </div>
  );
}

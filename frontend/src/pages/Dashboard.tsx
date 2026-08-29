import { useCallback, useEffect, useState } from 'react';
import { api, ApiError, type DashboardData } from '../api/client';
import StatCard from '../components/StatCard';
import { SkeletonGrid } from '../components/LoadingState';
import ErrorState from '../components/ErrorState';
import EmptyState from '../components/EmptyState';

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await api.dashboard();
      setData(result);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail || err.message
          : 'Failed to load dashboard data';
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (loading) {
    return (
      <div>
        <h2 className="text-2xl font-bold text-slate-900 mb-6">Dashboard</h2>
        <SkeletonGrid count={4} />
      </div>
    );
  }

  if (error) {
    return (
      <div>
        <h2 className="text-2xl font-bold text-slate-900 mb-6">Dashboard</h2>
        <ErrorState
          title="Unable to reach database"
          message={error}
          onRetry={load}
        />
      </div>
    );
  }

  if (!data) return null;

  return (
    <div>
      <h2 className="text-2xl font-bold text-slate-900 mb-2">Dashboard</h2>
      <p className="text-slate-500 mb-6">
        Real-time overview of your logistics network health and risk exposure.
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard title="Total Shipments" value={data.total_shipments} accent="blue" />
        <StatCard title="Active Hubs" value={data.active_hubs} accent="green" />
        <StatCard
          title="Delayed Shipments"
          value={data.delayed_shipments}
          accent="amber"
          subtitle="Includes at-risk status"
        />
        <StatCard
          title="High-Risk Routes"
          value={data.high_risk_routes}
          accent="red"
          subtitle="Hub connections above risk threshold"
        />
      </div>

      <div className="bg-white rounded-lg border border-slate-200 shadow-sm">
        <div className="px-6 py-4 border-b border-slate-100">
          <h3 className="text-lg font-semibold text-slate-900">Top Impacted Customers</h3>
          <p className="text-sm text-slate-500">Customers with delayed or at-risk shipments</p>
        </div>
        {data.top_impacted_customers.length === 0 ? (
          <EmptyState
            title="No impacted customers"
            message="All shipments are currently on schedule."
          />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="bg-slate-50 text-left text-slate-500">
                  <th className="px-6 py-3 font-medium">Customer</th>
                  <th className="px-6 py-3 font-medium">Impacted Shipments</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.top_impacted_customers.map((c) => (
                  <tr key={c.customer_id} className="hover:bg-slate-50">
                    <td className="px-6 py-3 font-medium text-slate-900">{c.name}</td>
                    <td className="px-6 py-3">
                      <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-amber-100 text-amber-800">
                        {c.impacted_count}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

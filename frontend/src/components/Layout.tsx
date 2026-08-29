import { NavLink, Outlet } from 'react-router-dom';

const navItems = [
  { to: '/', label: 'Dashboard' },
  { to: '/network', label: 'Network Explorer' },
  { to: '/shipments', label: 'Shipment Search' },
  { to: '/disruptions', label: 'Disruption Analysis' },
  { to: '/routes', label: 'Route Recommendation' },
];

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-brand-900 text-white shadow-lg">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div>
              <h1 className="text-xl font-bold tracking-tight">
                Logistics Network Risk Explorer
              </h1>
              <p className="text-brand-100 text-sm mt-0.5">
                Graph-powered supply chain disruption analysis
              </p>
            </div>
            <nav className="flex flex-wrap gap-1">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    `px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                      isActive
                        ? 'bg-white text-brand-900'
                        : 'text-brand-100 hover:bg-brand-700 hover:text-white'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
          </div>
        </div>
      </header>
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Outlet />
      </main>
      <footer className="border-t border-slate-200 py-4 text-center text-sm text-slate-500">
        Logistics Network Risk Explorer &mdash; CognoDB + FastAPI + React
      </footer>
    </div>
  );
}

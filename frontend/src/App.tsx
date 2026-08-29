import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Layout from './components/Layout';
import Dashboard from './pages/Dashboard';
import NetworkExplorer from './pages/NetworkExplorer';
import ShipmentSearch from './pages/ShipmentSearch';
import DisruptionAnalysis from './pages/DisruptionAnalysis';
import RouteRecommendation from './pages/RouteRecommendation';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/network" element={<NetworkExplorer />} />
          <Route path="/shipments" element={<ShipmentSearch />} />
          <Route path="/disruptions" element={<DisruptionAnalysis />} />
          <Route path="/routes" element={<RouteRecommendation />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

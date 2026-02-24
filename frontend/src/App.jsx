import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AuthProvider, useAuth } from './lib/auth';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import TransactionsPage from './pages/TransactionsPage';
import ImportPage from './pages/ImportPage';
import MenuPage from './pages/MenuPage';

const queryClient = new QueryClient();

// Placeholder pages
const AlertsPage = () => (
  <div>
    <h1>Alerts</h1>
    <p style={{ color: 'var(--text-secondary)' }}>Alert management coming soon...</p>
  </div>
);

const ReportsPage = () => (
  <div>
    <h1>Reports</h1>
    <p style={{ color: 'var(--text-secondary)' }}>Financial reports coming soon...</p>
  </div>
);

const SettingsPage = () => (
  <div>
    <h1>Settings</h1>
    <p style={{ color: 'var(--text-secondary)' }}>Account settings coming soon...</p>
  </div>
);

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();

  if (loading) return null;
  if (!user) return <Navigate to="/login" replace />;

  return children;
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/" element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }>
              <Route index element={<DashboardPage />} />
              <Route path="transactions" element={<TransactionsPage />} />
              <Route path="import" element={<ImportPage />} />
              <Route path="menu" element={<MenuPage />} />
              <Route path="alerts" element={<AlertsPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;

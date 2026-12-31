import { Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './lib/auth';
import { Layout } from './components/Layout';
import { Spinner } from './components/ui';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { AttendancePage } from './pages/AttendancePage';
import { CustomersPage } from './pages/CustomersPage';
import { CustomerDetailPage } from './pages/CustomerDetailPage';
import { MembershipsPage } from './pages/MembershipsPage';
import { PaymentsPage } from './pages/PaymentsPage';
import { PaymentValidationPage } from './pages/PaymentValidationPage';
import { RoutinesPage } from './pages/RoutinesPage';
import { FinancePage } from './pages/FinancePage';
import { CashClosingsPage } from './pages/CashClosingsPage';
import { ReportsPage } from './pages/ReportsPage';
import { SettingsPage } from './pages/SettingsPage';

function Protected({ children, roles }: { children: JSX.Element; roles?: string[] }) {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="Verificando sesión…" />;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) {
    return <Navigate to={user.role === 'TRAINER' ? '/routines' : '/dashboard'} replace />;
  }
  return children;
}

function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner />;
  if (!user) return <Navigate to="/login" replace />;
  return <Navigate to={user.role === 'TRAINER' ? '/routines' : '/dashboard'} replace />;
}

export function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <Protected>
              <Layout />
            </Protected>
          }
        >
          <Route index element={<HomeRedirect />} />
          <Route path="dashboard" element={<Protected roles={['ADMIN', 'RECEPTIONIST']}><DashboardPage /></Protected>} />
          <Route path="attendance" element={<Protected roles={['ADMIN', 'RECEPTIONIST']}><AttendancePage /></Protected>} />
          <Route path="customers" element={<CustomersPage />} />
          <Route path="customers/:id" element={<CustomerDetailPage />} />
          <Route path="memberships" element={<Protected roles={['ADMIN', 'RECEPTIONIST']}><MembershipsPage /></Protected>} />
          <Route path="payments" element={<Protected roles={['ADMIN', 'RECEPTIONIST']}><PaymentsPage /></Protected>} />
          <Route path="payment-validation" element={<Protected roles={['ADMIN', 'RECEPTIONIST']}><PaymentValidationPage /></Protected>} />
          <Route path="routines" element={<Protected roles={['ADMIN', 'TRAINER']}><RoutinesPage /></Protected>} />
          <Route path="finance" element={<Protected roles={['ADMIN']}><FinancePage /></Protected>} />
          <Route path="cash-closings" element={<Protected roles={['ADMIN']}><CashClosingsPage /></Protected>} />
          <Route path="reports" element={<Protected roles={['ADMIN', 'RECEPTIONIST']}><ReportsPage /></Protected>} />
          <Route path="settings" element={<Protected roles={['ADMIN']}><SettingsPage /></Protected>} />
        </Route>
        <Route path="*" element={<HomeRedirect />} />
      </Routes>
    </AuthProvider>
  );
}

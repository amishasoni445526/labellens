import { Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './api/AuthContext';
import Navbar from './components/Navbar';
import AuthPage from './pages/AuthPage';
import ScanPage from './pages/ScanPage';
import ResultsPage from './pages/ResultsPage';
import HistoryPage from './pages/HistoryPage';
import ComparePage from './pages/ComparePage';
import ProfilePage from './pages/ProfilePage';
import DailyLogPage from './pages/DailyLogPage';

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="mx-auto max-w-4xl px-4 py-10 space-y-4">
        <div className="skeleton h-8 w-56" />
        <div className="skeleton h-48 w-full" />
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/auth" replace />;
  }
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <div className="min-h-[100dvh] flex flex-col bg-[#F6F7F4] text-[#151B16]">
        <Navbar />
        <main className="flex-1 safe-pb">
          <Routes>
            <Route path="/auth" element={<AuthPage />} />
            {/* Guest Quick Scan is allowed on / and /results/guest-preview */}
            <Route path="/" element={<ScanPage />} />
            <Route path="/results/:id" element={<ResultsPage />} />
            <Route
              path="/log"
              element={
                <ProtectedRoute>
                  <DailyLogPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/history"
              element={
                <ProtectedRoute>
                  <HistoryPage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/compare"
              element={
                <ProtectedRoute>
                  <ComparePage />
                </ProtectedRoute>
              }
            />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <ProfilePage />
                </ProtectedRoute>
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </main>
      </div>
    </AuthProvider>
  );
}

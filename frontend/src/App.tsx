import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./stores/authStore";
import LandingPage from "./pages/LandingPage";
import SessionsPage from "./pages/SessionsPage";
import OnboardingPage from "./pages/OnboardingPage";
import DashboardPage from "./pages/DashboardPage";
import OAuthCallbackPage from "./pages/OAuthCallbackPage";

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { token, loading } = useAuth();
  if (loading) return <div className="container" style={{ textAlign: "center", paddingTop: "3rem", color: "var(--text-muted)" }}>Loading…</div>;
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function GuestRoute({ children }: { children: React.ReactNode }) {
  const { token, loading } = useAuth();
  if (loading) return null;
  if (token) return <Navigate to="/sessions" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<GuestRoute><LandingPage /></GuestRoute>} />
      <Route path="/login" element={<GuestRoute><LandingPage /></GuestRoute>} />
      <Route path="/signup" element={<GuestRoute><LandingPage /></GuestRoute>} />
      <Route path="/oauth/callback" element={<OAuthCallbackPage />} />
      <Route path="/sessions" element={<PrivateRoute><SessionsPage /></PrivateRoute>} />
      <Route path="/sessions/:id/onboarding" element={<PrivateRoute><OnboardingPage /></PrivateRoute>} />
      <Route path="/sessions/:id" element={<PrivateRoute><DashboardPage /></PrivateRoute>} />
    </Routes>
  );
}

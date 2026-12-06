import { Navigate, Route, Routes } from "react-router-dom";
import { ReactNode } from "react";
import { useAuth } from "./auth";
import Landing from "./pages/Landing";
import AuthPage from "./pages/AuthPage";
import Dashboard from "./pages/Dashboard";
import Scanner from "./pages/Scanner";
import History from "./pages/History";
import Privacy from "./pages/Privacy";
import Admin from "./pages/Admin";
import Report from "./pages/Report";
import Chains from "./pages/Chains";
import ChainDetail from "./pages/ChainDetail";
import Identity from "./pages/Identity";
function Protected({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-slate-400">Loading…</div>;
  return user ? <>{children}</> : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<AuthPage mode="login" />} />
        <Route path="/register" element={<AuthPage mode="register" />} />
        <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
        <Route path="/scan" element={<Protected><Scanner /></Protected>} />
        <Route path="/history" element={<Protected><History /></Protected>} />
        <Route path="/privacy" element={<Protected><Privacy /></Protected>} />
        <Route path="/admin" element={<Protected><Admin /></Protected>} />
        <Route path="/reports/:id" element={<Protected><Report /></Protected>} />
        <Route path="/chains" element={<Protected><Chains /></Protected>} />
        <Route path="/chains/:id" element={<Protected><ChainDetail /></Protected>} />
        <Route path="/identity" element={<Protected><Identity /></Protected>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}

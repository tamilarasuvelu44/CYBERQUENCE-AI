import { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

const link = ({ isActive }: { isActive: boolean }) =>
  `rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? "bg-white/10 text-cyan-glow" : "text-slate-400 hover:text-slate-100"}`;

export default function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  return (
    <div className="mx-auto max-w-6xl px-6 py-6">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-3">
        <span className="text-xl font-bold">CYBER<span className="text-cyan-glow">QUENCE</span> AI</span>
        <nav className="flex items-center gap-1" aria-label="Main">
          <NavLink to="/dashboard" className={link}>Dashboard</NavLink>
          <NavLink to="/scan" className={link}>Scanner</NavLink>
          <NavLink to="/history" className={link}>History</NavLink>
          <NavLink to="/chains" className={link}>Chains</NavLink>
          <NavLink to="/identity" className={link}>Identity</NavLink>
          <NavLink to="/privacy" className={link}>Privacy</NavLink>
          {user?.role === "admin" && <NavLink to="/admin" className={link}>Admin</NavLink>}
        </nav>
        <div className="flex items-center gap-3">
          <span className="hidden text-sm text-slate-400 sm:inline">{user?.full_name}</span>
          <button className="btn-ghost !py-1.5" onClick={() => { logout(); navigate("/"); }}>Log out</button>
        </div>
      </header>
      {children}
    </div>
  );
}

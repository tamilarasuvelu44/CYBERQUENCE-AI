import { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

const link = ({ isActive }: { isActive: boolean }) =>
  `app-nav-link ${isActive ? "app-nav-link-active" : ""}`;

export default function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  return (
    <div className="app-shell">
      <header className="app-header">
        <NavLink to="/" className="brand-mark app-brand" aria-label="CYBERQUENCE AI home">
          <span className="brand-glyph" aria-hidden="true"><i /><i /><i /></span>
          <span>CYBER<span>QUENCE</span> AI</span>
        </NavLink>
        <nav className="app-nav" aria-label="Main">
          <NavLink to="/dashboard" className={link}>Overview</NavLink>
          <NavLink to="/scan" className={link}>Scanner</NavLink>
          <NavLink to="/history" className={link}>History</NavLink>
          <NavLink to="/chains" className={link}>Threat chains</NavLink>
          <NavLink to="/identity" className={link}>Identity graph</NavLink>
          {user?.role === "admin" && <NavLink to="/admin" className={link}>Admin</NavLink>}
        </nav>
        <div className="app-user">
          <NavLink to="/privacy" className="privacy-link">Privacy</NavLink>
          <span>{user?.full_name}</span>
          <button aria-label="Log out" onClick={() => { logout(); navigate("/"); }}>Log out</button>
        </div>
      </header>
      <main className="app-content">{children}</main>
    </div>
  );
}

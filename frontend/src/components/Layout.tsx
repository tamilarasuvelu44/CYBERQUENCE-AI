"use client";

import { ReactNode, useState } from "react";
import { NavLink, useNavigate } from "../routerCompat";
import { useAuth } from "../auth";
import { Button } from "./ui";

const link = ({ isActive }: { isActive: boolean }) =>
  `app-nav-link ${isActive ? "app-nav-link-active" : ""}`;

const dashboardLink = ({ isActive }: { isActive: boolean }) =>
  `dashboard-sidebar-link ${isActive ? "dashboard-sidebar-link--active" : ""}`;

export default function Layout({ children, dashboard = false }: { children: ReactNode; dashboard?: boolean }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  return (
    <div className={`app-shell${dashboard ? " app-shell--dashboard" : ""}`}>
      <header className={`app-header${dashboard ? " app-header--dashboard" : ""}`}>
        <NavLink to="/" className="brand-mark app-brand" aria-label="CYBERQUENCE AI home">
          <span className="brand-glyph" aria-hidden="true"><i /><i /><i /></span>
          <span>CYBER<span>QUENCE</span> AI</span>
        </NavLink>
        {dashboard ? (
          <div className="dashboard-header-actions">
            <Button
              variant="secondary"
              className="dashboard-menu-toggle"
              aria-expanded={!sidebarCollapsed}
              aria-controls="dashboard-sidebar"
              onClick={() => setSidebarCollapsed((collapsed) => !collapsed)}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M4 6h16M4 12h16M4 18h16" />
              </svg>
              <span>{sidebarCollapsed ? "Show navigation" : "Hide navigation"}</span>
            </Button>
            <div className="app-user dashboard-user">
              <span className="dashboard-user-name">{user?.full_name}</span>
              <button aria-label="Log out" onClick={() => { logout(); navigate("/"); }}>Log out</button>
            </div>
          </div>
        ) : (
          <>
            <nav className="app-nav" aria-label="Main">
              <NavLink to="/dashboard" className={link}>Overview</NavLink>
              <NavLink to="/scan" className={link}>Scanner</NavLink>
              <NavLink to="/assistant" className={link}>AI assistant</NavLink>
              <NavLink to="/history" className={link}>History</NavLink>
              <NavLink to="/chains" className={link}>Threat chains</NavLink>
              <NavLink to="/identity" className={link}>Identity graph</NavLink>
              {user?.role === "admin" && <NavLink to="/admin" className={link}>Admin</NavLink>}
            </nav>
            <div className="app-user">
              <NavLink to="/settings" className="privacy-link">Settings</NavLink>
              <span>{user?.full_name}</span>
              <button aria-label="Log out" onClick={() => { logout(); navigate("/"); }}>Log out</button>
            </div>
          </>
        )}
      </header>
      {dashboard ? (
        <div className={`dashboard-workspace${sidebarCollapsed ? " dashboard-workspace--collapsed" : ""}`}>
          <aside id="dashboard-sidebar" className="dashboard-sidebar" hidden={sidebarCollapsed}>
            <p className="dashboard-sidebar-title">Workspace</p>
            <nav aria-label="Security console">
              <NavLink to="/dashboard" end className={dashboardLink}>Overview</NavLink>
              <NavLink to="/scan" className={dashboardLink}>Scanner</NavLink>
              <NavLink to="/assistant" className={dashboardLink}>AI assistant</NavLink>
              <NavLink to="/history" className={dashboardLink}>Scan history</NavLink>
              <NavLink to="/chains" className={dashboardLink}>Threat chains</NavLink>
              <NavLink to="/identity" className={dashboardLink}>Identity graph</NavLink>
              <NavLink to="/threat-intelligence" className={dashboardLink}>Threat intelligence</NavLink>
              <NavLink to="/models" className={dashboardLink}>Model performance</NavLink>
              {user?.role === "admin" && <NavLink to="/admin" className={dashboardLink}>Admin console</NavLink>}
              <NavLink to="/settings" className={dashboardLink}>Settings</NavLink>
            </nav>
          </aside>
          <main className="app-content dashboard-content">{children}</main>
        </div>
      ) : (
        <main className="app-content">{children}</main>
      )}
    </div>
  );
}

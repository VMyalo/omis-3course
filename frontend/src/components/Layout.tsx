import { useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useRequest } from "../hooks/useRequest";
import type { Role } from "../types";
import { RolePill } from "./ui";

interface NavItem {
  to: string;
  label: string;
  icon: string;
  roles?: Role[];
}

const NAV_ITEMS: NavItem[] = [
  { to: "/dashboard", label: "Главная", icon: "⌂" },
  { to: "/courses", label: "Курсы", icon: "▤" },
  { to: "/leaderboard", label: "Рейтинг", icon: "★" },
  { to: "/badges", label: "Достижения", icon: "◆" },
  { to: "/analytics", label: "Аналитика", icon: "◫", roles: ["teacher"] },
  { to: "/notifications", label: "Уведомления", icon: "◌" },
];

const PAGE_TITLES: Record<string, string> = {
  "/dashboard": "Главная",
  "/courses": "Курсы",
  "/leaderboard": "Рейтинг",
  "/badges": "Достижения",
  "/analytics": "Аналитика",
  "/notifications": "Уведомления",
};

export function Layout() {
  const { user, logout, can } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  const { data: notifications } = useRequest(() => api.notifications.list(), [
    location.pathname,
  ]);
  const unread = notifications?.filter((item) => !item.is_read).length ?? 0;

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  const title =
    PAGE_TITLES[location.pathname] ??
    (location.pathname.startsWith("/courses/") ? "Курс" : "OMIS");

  return (
    <div className="app-shell">
      <button
        type="button"
        className="mobile-menu-btn"
        onClick={() => setMenuOpen((value) => !value)}
        aria-label="Открыть меню"
      >
        ☰
      </button>

      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <span className="brand-mark">O</span>
          <div>
            <strong>OMIS</strong>
            <span className="brand-caption">платформа обучения</span>
          </div>
        </div>

        <nav className="side-nav" aria-label="Основная навигация">
          {NAV_ITEMS.filter((item) => !item.roles || can(item.roles)).map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link ${isActive ? "nav-link-active" : ""}`}
              onClick={() => setMenuOpen(false)}
            >
              <span className="nav-icon" aria-hidden="true">{item.icon}</span>
              <span>{item.label}</span>
              {item.to === "/notifications" && unread > 0 && (
                <span className="nav-count">{unread}</span>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <span className="avatar">{(user?.full_name ?? "?").slice(0, 1).toUpperCase()}</span>
            <div className="sidebar-user-info">
              <strong>{user?.full_name}</strong>
              {user && <RolePill role={user.role} />}
            </div>
          </div>
          <button type="button" className="logout-btn" onClick={handleLogout}>
            Выйти
          </button>
        </div>
      </aside>

      {menuOpen && (
        <div className="sidebar-backdrop" onClick={() => setMenuOpen(false)} role="presentation" />
      )}

      <div className="main-area">
        <header className="topbar">
          <h2>{title}</h2>
          <div className="topbar-right">
            <span className="topbar-xp">✦ {user?.xp ?? 0} XP</span>
            <NavLink to="/notifications" className="bell" aria-label="Уведомления">
              ◌
              {unread > 0 && <span className="bell-dot">{unread}</span>}
            </NavLink>
            <span className="topbar-user">{user?.full_name}</span>
          </div>
        </header>

        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

function initials(first: string, last: string) {
  return `${first.charAt(0)}${last.charAt(0)}`.toUpperCase();
}

export function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">C</span>
          <div>
            <strong>CasaLibro</strong>
            <small>Your personal library</small>
          </div>
        </div>

        <nav className="nav">
          <NavLink to="/library" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            <span className="nav-icon">▤</span> My Library
          </NavLink>
          <NavLink to="/books" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            <span className="nav-icon">▥</span> Catalog
          </NavLink>
          <NavLink to="/profile" className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}>
            <span className="nav-icon">◉</span> Profile
          </NavLink>
        </nav>

        {user && (
          <div className="sidebar-user">
            <div className="avatar">
              {user.avatar_url ? (
                <img src={user.avatar_url} alt="" referrerPolicy="no-referrer" />
              ) : (
                initials(user.first_name, user.last_name)
              )}
            </div>
            <div className="sidebar-user-info">
              <strong>
                {user.first_name} {user.last_name}
              </strong>
              <small>@{user.username}</small>
            </div>
            <button className="icon-button" onClick={handleLogout} title="Log out" aria-label="Log out">
              ⏻
            </button>
          </div>
        )}
      </aside>

      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}

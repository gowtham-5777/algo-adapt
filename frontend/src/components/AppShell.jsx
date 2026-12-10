import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, Link } from "react-router-dom";
import {
  LayoutDashboard,
  Network,
  Library,
  ChartNoAxesCombined,
  History,
  PanelLeftClose,
  PanelLeftOpen,
  LogOut,
} from "lucide-react";
import { useAuth } from "../context/contexts";
import { api } from "../services/api";
import { ThemeToggle, StartButton } from "./ui";

const navigation = [
  ["/dashboard", "Dashboard", LayoutDashboard],
  ["/roadmap", "DSA Mind Map", Network],
  ["/questions", "Problem Bank", Library],
  ["/progress", "Progress & Gaps", ChartNoAxesCombined],
  ["/history", "Attempt History", History],
];
export default function AppShell() {
  const [collapsed, setCollapsed] = useState(false),
    [health, setHealth] = useState(null);
  const { user, logout } = useAuth();
  const { pathname } = useLocation();
  const title =
    navigation.find((n) => n[0] === pathname)?.[1] || "Assessment Studio";
  useEffect(() => {
    const controller = new AbortController();
    async function check() {
      try {
        const value = await api("/health", { signal: controller.signal });
        if (!controller.signal.aborted) setHealth(value);
      } catch {
        if (!controller.signal.aborted) setHealth({ status: "offline" });
      }
    }
    check();
    const timer = setInterval(check, 30000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, []);
  return (
    <div className={`app-shell ${collapsed ? "collapsed" : ""}`}>
      <aside className="sidebar">
        <Link className="wordmark" to="/dashboard">
          <span className="brand-symbol">a.</span>
          <span className="nav-label">
            AlgoAdapt <sup>DSA</sup>
          </span>
        </Link>
        <p className="eyebrow nav-label">YOUR LEARNING WORKSPACE</p>
        <nav>
          {navigation.map(([to, label, Icon]) => (
            <NavLink key={to} to={to} title={label}>
              <Icon size={19} />
              <span className="nav-label">{label}</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-note nav-label">
          <span className="eyebrow">A LITTLE EVERY DAY</span>
          <p>
            Better reasoning.
            <br />
            Lasting understanding.
          </p>
          <span className="tiny">Evidence, before assumptions.</span>
        </div>
        <div className="profile">
          <div className="avatar">{user.full_name?.slice(0, 1) || "L"}</div>
          <div className="nav-label">
            <strong>{user.full_name}</strong>
            <small>Learner workspace</small>
          </div>
          <button onClick={logout} aria-label="Log out" title="Log out">
            <LogOut size={17} />
          </button>
        </div>
      </aside>
      <div className="workspace">
        <header className="utility">
          <button
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => setCollapsed(!collapsed)}
          >
            {collapsed ? (
              <PanelLeftOpen size={20} />
            ) : (
              <PanelLeftClose size={20} />
            )}
          </button>
          <div className="breadcrumb">
            Workspace <span>/</span> <strong>{title}</strong>
          </div>
          <div className="utility-right">
            <span
              className="health"
              title={health?.llm_model || "Checking backend"}
            >
              <i />
              Backend{" "}
              {health?.status === "ok"
                ? "online"
                : health?.status === "offline"
                  ? "offline"
                  : "checking"}
              <small>{health?.llm_model}</small>
            </span>
            <ThemeToggle />
            <StartButton>Start Adaptive Session</StartButton>
          </div>
        </header>
        <main className="page" key={pathname}>
          <Outlet />
        </main>
        <footer className="workspace-footer">
          <span>ALGOADAPT / LEARN WITH INTENTION</span>
          <span>Evidence-led. Deterministically guided.</span>
        </footer>
      </div>
    </div>
  );
}

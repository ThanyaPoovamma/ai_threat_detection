import React from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Info,
  LayoutDashboard,
  Shield,
  Radar,
} from "lucide-react";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "traffic", label: "Network Traffic", icon: Activity },
  { id: "detection", label: "Threat Detection", icon: Radar },
  { id: "alerts", label: "Alerts", icon: AlertTriangle },
  { id: "performance", label: "Model Performance", icon: BarChart3 },
  { id: "about", label: "About Project", icon: Info },
];

export default function Sidebar({ activePage, onSelectPage, health, isOpen, onClose }) {
  const isHealthy = health && health.status === "healthy";

  return (
    <aside className={`sidebar ${isOpen ? "open" : ""}`}>
      <div className="brand">
        <div className="brand-icon">
          <Shield size={20} />
        </div>
        <div>
          <div className="brand-title">NetGuard AI</div>
          <div className="brand-subtitle">NIDS Research</div>
        </div>
      </div>

      <nav className="nav-list" aria-label="Primary Navigation">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-btn ${active ? "active" : ""}`}
              onClick={() => {
                onSelectPage(item.id);
                if (onClose) onClose();
              }}
            >
              <Icon size={18} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div style={{ marginBottom: 6, fontWeight: 600, color: "var(--text-primary)" }}>
          <span className={`status-dot ${isHealthy ? "online" : "offline"}`} />
          {isHealthy ? "Backend Connected" : "Backend Unavailable"}
        </div>
        <div>
          Models: {health?.models_loaded ? "RF + Isolation Forest" : "Not Loaded"}
        </div>
        <div>SQLite Flows: {health?.total_records_in_db ?? 0}</div>
      </div>
    </aside>
  );
}

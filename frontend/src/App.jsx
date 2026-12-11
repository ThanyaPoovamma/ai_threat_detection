import React, { useCallback, useEffect, useState } from "react";
import { Menu } from "lucide-react";
import Sidebar from "./components/Sidebar";
import OverviewPage from "./pages/OverviewPage";
import TrafficPage from "./pages/TrafficPage";
import DetectionPage from "./pages/DetectionPage";
import AlertsPage from "./pages/AlertsPage";
import PerformancePage from "./pages/PerformancePage";
import AboutPage from "./pages/AboutPage";
import { getHealth, getMetrics } from "./services/api";

const PAGE_TITLES = {
  overview: {
    title: "Security Overview",
    subtitle: "Summary of analysed network flows and suspicious-traffic indicators",
  },
  traffic: {
    title: "Network Traffic",
    subtitle: "Inspect stored flows, destination ports, and upload CSV batches",
  },
  detection: {
    title: "Threat Detection",
    subtitle: "Inspect individual flow records with dual-model ML scoring",
  },
  alerts: {
    title: "Alerts & Triage",
    subtitle: "Review severity-categorised indicators stored in SQLite",
  },
  performance: {
    title: "Model Performance",
    subtitle: "Held-out evaluation metrics and feature importance",
  },
  about: {
    title: "About Project",
    subtitle: "Architecture, technology stack, and academic prototype limitations",
  },
};

export default function App() {
  const [activePage, setActivePage] = useState("overview");
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [metricsLoading, setMetricsLoading] = useState(true);
  const [metricsError, setMetricsError] = useState("");

  const refreshGlobalData = useCallback(async () => {
    setMetricsLoading(true);
    setMetricsError("");
    try {
      const [healthData, metricsData] = await Promise.all([getHealth(), getMetrics()]);
      setHealth(healthData);
      setMetrics(metricsData);
    } catch (err) {
      setMetricsError(err.message);
      setHealth(null);
    } finally {
      setMetricsLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshGlobalData();
  }, [refreshGlobalData]);

  const currentHeader = PAGE_TITLES[activePage] || PAGE_TITLES.overview;

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onSelectPage={setActivePage}
        health={health}
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
      />

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              type="button"
              className="mobile-menu-btn"
              aria-label="Toggle navigation menu"
              onClick={() => setSidebarOpen((prev) => !prev)}
            >
              <Menu size={18} />
            </button>
            <div>
              <h1 className="page-title">{currentHeader.title}</h1>
              <div className="page-subtitle">{currentHeader.subtitle}</div>
            </div>
          </div>
          <span className="badge badge-low">Academic Defensive Prototype</span>
        </header>

        <main className="content">
          {activePage === "overview" ? (
            <OverviewPage
              metrics={metrics}
              loading={metricsLoading}
              error={metricsError}
              onRefresh={refreshGlobalData}
              onNavigate={setActivePage}
            />
          ) : null}

          {activePage === "traffic" ? (
            <TrafficPage onDataUpdated={refreshGlobalData} />
          ) : null}

          {activePage === "detection" ? (
            <DetectionPage onDataUpdated={refreshGlobalData} />
          ) : null}

          {activePage === "alerts" ? (
            <AlertsPage onDataUpdated={refreshGlobalData} />
          ) : null}

          {activePage === "performance" ? <PerformancePage /> : null}

          {activePage === "about" ? <AboutPage /> : null}
        </main>
      </div>
    </div>
  );
}

import React from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Percent,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import StatCard from "../components/StatCard";
import SeverityBadge from "../components/SeverityBadge";

export default function OverviewPage({ metrics, loading, error, onRefresh, onNavigate }) {
  if (loading && !metrics) {
    return <div className="card">Loading overview metrics from backend...</div>;
  }

  if (error) {
    return (
      <div className="notice-banner error">
        <AlertTriangle size={18} />
        <div>
          <strong>Unable to load metrics:</strong> {error}
        </div>
      </div>
    );
  }

  if (!metrics) return null;

  const severityChartData = [
    { name: "Low", count: metrics.severity_breakdown?.Low ?? 0, fill: "#38bdf8" },
    { name: "Medium", count: metrics.severity_breakdown?.Medium ?? 0, fill: "#f59e0b" },
    { name: "High", count: metrics.severity_breakdown?.High ?? 0, fill: "#ef4444" },
  ];

  return (
    <>
      <div className="notice-banner">
        <ShieldAlert size={18} color="var(--accent-cyan)" style={{ flexShrink: 0, marginTop: 2 }} />
        <div>
          <strong>Academic Prototype Notice:</strong> {metrics.disclaimer}
        </div>
      </div>

      <div className="toolbar">
        <div className="card-subtitle">
          Live counts aggregated from SQLite ({metrics.open_alerts} open alerts awaiting review)
        </div>
        <button type="button" className="btn btn-secondary btn-sm" onClick={onRefresh}>
          <RefreshCw size={14} />
          Refresh Metrics
        </button>
      </div>

      <div className="kpi-grid">
        <StatCard
          label="Total Records Analysed"
          value={metrics.total_records.toLocaleString()}
          helper="Persisted network-flow records"
          icon={Activity}
          accentColor="var(--accent-cyan)"
        />
        <StatCard
          label="Normal Traffic"
          value={metrics.normal_count.toLocaleString()}
          helper="Within baseline behaviour"
          icon={CheckCircle2}
          accentColor="var(--status-normal)"
        />
        <StatCard
          label="Suspicious Traffic"
          value={metrics.suspicious_count.toLocaleString()}
          helper="Flagged indicators for review"
          icon={AlertTriangle}
          accentColor="var(--status-medium)"
        />
        <StatCard
          label="Suspicious Percentage"
          value={`${metrics.suspicious_percentage}%`}
          helper={`${metrics.total_alerts} total alerts logged`}
          icon={Percent}
          accentColor="#3b82f6"
        />
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Traffic Distribution</div>
              <div className="card-subtitle">Normal vs. suspicious flow classification</div>
            </div>
          </div>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie
                  data={metrics.traffic_distribution}
                  dataKey="count"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={62}
                  outerRadius={94}
                  paddingAngle={3}
                >
                  {metrics.traffic_distribution.map((entry) => (
                    <Cell key={entry.name} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#091224",
                    borderColor: "#1e2f4f",
                    color: "#e6eefb",
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Alert Severity Breakdown</div>
              <div className="card-subtitle">Distribution across Low, Medium, and High alerts</div>
            </div>
          </div>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={severityChartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2f4f" />
                <XAxis dataKey="name" stroke="#9bb0d1" />
                <YAxis stroke="#9bb0d1" allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#091224",
                    borderColor: "#1e2f4f",
                    color: "#e6eefb",
                  }}
                />
                <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                  {severityChartData.map((entry) => (
                    <Cell key={entry.name} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Recent Alerts</div>
            <div className="card-subtitle">Latest suspicious indicators requiring human review</div>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => onNavigate("alerts")}
          >
            View All Alerts
          </button>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Flow ID</th>
                <th>Severity</th>
                <th>Source → Destination</th>
                <th>Port</th>
                <th>Risk Score</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {metrics.recent_alerts.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ color: "var(--text-secondary)" }}>
                    No alerts recorded yet. Upload a CSV or inspect a flow to begin.
                  </td>
                </tr>
              ) : (
                metrics.recent_alerts.map((alert) => (
                  <tr key={alert.id}>
                    <td className="mono">{alert.flow_id}</td>
                    <td>
                      <SeverityBadge value={alert.severity} />
                    </td>
                    <td className="mono">
                      {alert.source_ip} → {alert.destination_ip}
                    </td>
                    <td className="mono">{alert.destination_port}</td>
                    <td className="mono">{alert.risk_score}/100</td>
                    <td>
                      <span className="badge badge-neutral">{alert.status}</span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}

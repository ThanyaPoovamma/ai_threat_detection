import React, { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import StatCard from "../components/StatCard";
import SeverityBadge from "../components/SeverityBadge";
import { getAlerts, updateAlertStatus } from "../services/api";

const STATUS_OPTIONS = ["Open", "Under Review", "Resolved", "Dismissed"];

export default function AlertsPage({ onDataUpdated }) {
  const [data, setData] = useState(null);
  const [severityFilter, setSeverityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [selectedAlert, setSelectedAlert] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [updatingId, setUpdatingId] = useState(null);

  async function loadAlerts(sev = severityFilter, stat = statusFilter) {
    setLoading(true);
    setError("");
    try {
      const res = await getAlerts({ severity: sev, status: stat, limit: 150 });
      setData(res);
      if (selectedAlert) {
        const refreshed = res.alerts.find((a) => a.id === selectedAlert.id);
        setSelectedAlert(refreshed || res.alerts[0] || null);
      } else if (res.alerts.length > 0) {
        setSelectedAlert(res.alerts[0]);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAlerts();
  }, []);

  async function handleStatusChange(alertId, nextStatus) {
    setUpdatingId(alertId);
    try {
      const updated = await updateAlertStatus(alertId, nextStatus);
      setSelectedAlert(updated);
      await loadAlerts(severityFilter, statusFilter);
      if (onDataUpdated) onDataUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <>
      <div className="kpi-grid">
        <StatCard label="Total Alerts" value={data?.total_alerts ?? 0} />
        <StatCard
          label="High Severity"
          value={data?.severity_counts?.High ?? 0}
          accentColor="var(--status-high)"
        />
        <StatCard
          label="Medium Severity"
          value={data?.severity_counts?.Medium ?? 0}
          accentColor="var(--status-medium)"
        />
        <StatCard
          label="Low Severity"
          value={data?.severity_counts?.Low ?? 0}
          accentColor="var(--status-low)"
        />
      </div>

      <div className="card">
        <div className="toolbar">
          <div className="toolbar-group">
            <select
              className="select"
              style={{ width: 160 }}
              value={severityFilter}
              onChange={(e) => {
                const next = e.target.value;
                setSeverityFilter(next);
                loadAlerts(next, statusFilter);
              }}
            >
              <option value="All">All Severities</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>

            <select
              className="select"
              style={{ width: 175 }}
              value={statusFilter}
              onChange={(e) => {
                const next = e.target.value;
                setStatusFilter(next);
                loadAlerts(severityFilter, next);
              }}
            >
              <option value="All">All Statuses</option>
              {STATUS_OPTIONS.map((opt) => (
                <option key={opt} value={opt}>
                  {opt}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => loadAlerts(severityFilter, statusFilter)}
          >
            <RefreshCw size={14} />
            Refresh Alerts
          </button>
        </div>
      </div>

      {error ? <div className="notice-banner error">{error}</div> : null}

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Alert History</div>
              <div className="card-subtitle">Select an alert row to inspect details</div>
            </div>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Flow ID</th>
                  <th>Severity</th>
                  <th>Port</th>
                  <th>Risk</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {loading && !data ? (
                  <tr>
                    <td colSpan={5}>Loading alert history...</td>
                  </tr>
                ) : (data?.alerts || []).length === 0 ? (
                  <tr>
                    <td colSpan={5} style={{ color: "var(--text-secondary)" }}>
                      No alerts match the selected filters.
                    </td>
                  </tr>
                ) : (
                  data.alerts.map((alert) => (
                    <tr
                      key={alert.id}
                      onClick={() => setSelectedAlert(alert)}
                      style={{
                        cursor: "pointer",
                        backgroundColor:
                          selectedAlert?.id === alert.id
                            ? "rgba(6, 182, 212, 0.08)"
                            : undefined,
                      }}
                    >
                      <td className="mono">{alert.flow_id}</td>
                      <td>
                        <SeverityBadge value={alert.severity} />
                      </td>
                      <td className="mono">{alert.destination_port}</td>
                      <td className="mono">{alert.risk_score}</td>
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

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Alert Details</div>
              <div className="card-subtitle">
                Human review workflow & contributing indicators
              </div>
            </div>
            {selectedAlert ? <SeverityBadge value={selectedAlert.severity} /> : null}
          </div>

          {!selectedAlert ? (
            <div style={{ color: "var(--text-secondary)" }}>
              Select an alert from the history table to view full details.
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div>
                <div className="card-subtitle">Summary</div>
                <div style={{ marginTop: 4, fontSize: "0.9rem" }}>{selectedAlert.summary}</div>
              </div>

              <div className="grid-2" style={{ fontSize: "0.85rem" }}>
                <div>
                  <span className="card-subtitle">Timestamp:</span>
                  <div className="mono">{selectedAlert.timestamp}</div>
                </div>
                <div>
                  <span className="card-subtitle">Flow Endpoints:</span>
                  <div className="mono">
                    {selectedAlert.source_ip} → {selectedAlert.destination_ip}:
                    {selectedAlert.destination_port}
                  </div>
                </div>
                <div>
                  <span className="card-subtitle">RF Confidence:</span>
                  <div className="mono">{(selectedAlert.rf_probability * 100).toFixed(1)}%</div>
                </div>
                <div>
                  <span className="card-subtitle">IF Anomaly Score:</span>
                  <div className="mono">
                    {(selectedAlert.if_anomaly_score * 100).toFixed(1)}%
                  </div>
                </div>
              </div>

              <div>
                <div className="card-subtitle" style={{ marginBottom: 6 }}>
                  Model Assessment
                </div>
                <div style={{ fontSize: "0.86rem" }}>{selectedAlert.model_agreement}</div>
              </div>

              <div>
                <div className="card-subtitle" style={{ marginBottom: 6 }}>
                  Triggered Indicators
                </div>
                <ul className="indicator-list">
                  {selectedAlert.indicators.map((ind, idx) => (
                    <li key={idx} className="indicator-item">
                      {ind}
                    </li>
                  ))}
                </ul>
              </div>

              <div>
                <div className="card-subtitle" style={{ marginBottom: 8 }}>
                  Update Analyst Review Status
                </div>
                <div className="toolbar-group">
                  {STATUS_OPTIONS.map((statusOption) => (
                    <button
                      key={statusOption}
                      type="button"
                      disabled={updatingId === selectedAlert.id}
                      className={`btn btn-sm ${
                        selectedAlert.status === statusOption
                          ? "btn-primary"
                          : "btn-secondary"
                      }`}
                      onClick={() => handleStatusChange(selectedAlert.id, statusOption)}
                    >
                      {statusOption}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}

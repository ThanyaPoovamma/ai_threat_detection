import React, { useState } from "react";
import { Radar, ShieldAlert } from "lucide-react";
import SeverityBadge from "../components/SeverityBadge";
import { detectFlow } from "../services/api";

const PRESETS = {
  normal_web: {
    source_ip: "192.168.1.42",
    destination_ip: "10.0.1.15",
    protocol: "TCP",
    duration_seconds: 2.4,
    bytes_sent: 2400,
    bytes_received: 18500,
    packets: 28,
    destination_port: 443,
    failed_connections: 0,
    unique_destinations: 2,
    syn_packet_ratio: 0.12,
  },
  suspicious_scan: {
    source_ip: "192.168.12.88",
    destination_ip: "198.51.100.44",
    protocol: "TCP",
    duration_seconds: 0.45,
    bytes_sent: 980,
    bytes_received: 120,
    packets: 18,
    destination_port: 22,
    failed_connections: 14,
    unique_destinations: 34,
    syn_packet_ratio: 0.88,
  },
  suspicious_exfil: {
    source_ip: "192.168.14.19",
    destination_ip: "198.51.100.99",
    protocol: "TCP",
    duration_seconds: 64.0,
    bytes_sent: 1850000,
    bytes_received: 6400,
    packets: 980,
    destination_port: 8443,
    failed_connections: 2,
    unique_destinations: 4,
    syn_packet_ratio: 0.24,
  },
};

export default function DetectionPage({ onDataUpdated }) {
  const [form, setForm] = useState(PRESETS.normal_web);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  function updateField(name, value) {
    setForm((prev) => ({ ...prev, [name]: value }));
  }

  function applyPreset(presetKey) {
    setForm(PRESETS[presetKey]);
    setError("");
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const payload = {
        source_ip: form.source_ip,
        destination_ip: form.destination_ip,
        protocol: form.protocol,
        duration_seconds: Number(form.duration_seconds),
        bytes_sent: Number(form.bytes_sent),
        bytes_received: Number(form.bytes_received),
        packets: Number(form.packets),
        destination_port: Number(form.destination_port),
        failed_connections: Number(form.failed_connections),
        unique_destinations: Number(form.unique_destinations),
        syn_packet_ratio: Number(form.syn_packet_ratio),
      };
      const res = await detectFlow(payload);
      setResult(res);
      if (onDataUpdated) onDataUpdated();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  const riskColor =
    result?.severity === "High"
      ? "var(--status-high)"
      : result?.severity === "Medium"
      ? "var(--status-medium)"
      : "var(--accent-cyan)";

  return (
    <>
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Single Flow Threat Inspection</div>
            <div className="card-subtitle">
              Submit network-flow attributes to evaluate Random Forest classification and
              Isolation Forest anomaly scoring
            </div>
          </div>
          <div className="toolbar-group">
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => applyPreset("normal_web")}
            >
              Preset: Normal HTTPS
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => applyPreset("suspicious_scan")}
            >
              Preset: Probe / High-SYN
            </button>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => applyPreset("suspicious_exfil")}
            >
              Preset: Outbound Asymmetry
            </button>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <div className="form-grid" style={{ marginBottom: 16 }}>
            <div className="field">
              <label htmlFor="duration_seconds">Duration (seconds)</label>
              <input
                id="duration_seconds"
                type="number"
                step="0.01"
                min="0"
                className="input"
                value={form.duration_seconds}
                onChange={(e) => updateField("duration_seconds", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="bytes_sent">Bytes Sent</label>
              <input
                id="bytes_sent"
                type="number"
                min="0"
                className="input"
                value={form.bytes_sent}
                onChange={(e) => updateField("bytes_sent", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="bytes_received">Bytes Received</label>
              <input
                id="bytes_received"
                type="number"
                min="0"
                className="input"
                value={form.bytes_received}
                onChange={(e) => updateField("bytes_received", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="packets">Packets</label>
              <input
                id="packets"
                type="number"
                min="1"
                className="input"
                value={form.packets}
                onChange={(e) => updateField("packets", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="destination_port">Destination Port (1-65535)</label>
              <input
                id="destination_port"
                type="number"
                min="1"
                max="65535"
                className="input"
                value={form.destination_port}
                onChange={(e) => updateField("destination_port", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="failed_connections">Failed Connections</label>
              <input
                id="failed_connections"
                type="number"
                min="0"
                className="input"
                value={form.failed_connections}
                onChange={(e) => updateField("failed_connections", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="unique_destinations">Unique Destinations</label>
              <input
                id="unique_destinations"
                type="number"
                min="1"
                className="input"
                value={form.unique_destinations}
                onChange={(e) => updateField("unique_destinations", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="syn_packet_ratio">SYN Packet Ratio (0-1)</label>
              <input
                id="syn_packet_ratio"
                type="number"
                step="0.01"
                min="0"
                max="1"
                className="input"
                value={form.syn_packet_ratio}
                onChange={(e) => updateField("syn_packet_ratio", e.target.value)}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="source_ip">Source IP (Reference)</label>
              <input
                id="source_ip"
                type="text"
                className="input"
                value={form.source_ip}
                onChange={(e) => updateField("source_ip", e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="destination_ip">Destination IP (Reference)</label>
              <input
                id="destination_ip"
                type="text"
                className="input"
                value={form.destination_ip}
                onChange={(e) => updateField("destination_ip", e.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="protocol">Protocol</label>
              <select
                id="protocol"
                className="select"
                value={form.protocol}
                onChange={(e) => updateField("protocol", e.target.value)}
              >
                <option value="TCP">TCP</option>
                <option value="UDP">UDP</option>
                <option value="ICMP">ICMP</option>
              </select>
            </div>
          </div>

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            <Radar size={16} />
            {submitting ? "Running ML Inference..." : "Analyse Flow"}
          </button>
        </form>

        {error ? (
          <div className="notice-banner error" style={{ marginTop: 14 }}>
            {error}
          </div>
        ) : null}
      </div>

      {result ? (
        <div className="grid-2">
          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">Detection Results & Risk Categorisation</div>
                <div className="card-subtitle">Flow {result.flow_record.flow_id}</div>
              </div>
              <SeverityBadge value={result.prediction} />
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
              <div>
                <div className="stat-label" style={{ marginBottom: 6 }}>
                  <span>Combined Risk Score</span>
                  <span className="mono" style={{ color: riskColor, fontWeight: 700 }}>
                    {result.risk_score} / 100 ({result.severity} Risk)
                  </span>
                </div>
                <div className="progress-track">
                  <div
                    className="progress-fill"
                    style={{
                      width: `${Math.min(100, Math.max(0, result.risk_score))}%`,
                      backgroundColor: riskColor,
                    }}
                  />
                </div>
              </div>

              <div className="grid-2">
                <div className="cm-cell">
                  <div className="card-subtitle">Random Forest Confidence</div>
                  <div className="stat-value" style={{ fontSize: "1.4rem", marginTop: 4 }}>
                    {(result.rf_probability * 100).toFixed(1)}%
                  </div>
                  <div className="stat-helper">Supervised suspicious probability</div>
                </div>
                <div className="cm-cell">
                  <div className="card-subtitle">Isolation Forest Anomaly</div>
                  <div className="stat-value" style={{ fontSize: "1.4rem", marginTop: 4 }}>
                    {(result.if_anomaly_score * 100).toFixed(1)}%
                  </div>
                  <div className="stat-helper">
                    {result.if_is_anomaly ? "Outlier flagged" : "Within normal region"}
                  </div>
                </div>
              </div>

              <div className="notice-banner warning">
                <ShieldAlert size={18} style={{ flexShrink: 0, marginTop: 2 }} />
                <div>
                  <div>{result.model_agreement}.</div>
                  <div style={{ marginTop: 4, color: "var(--text-secondary)" }}>
                    {result.disclaimer}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header">
              <div>
                <div className="card-title">Suspicious Feature Indicators</div>
                <div className="card-subtitle">
                  Transparent rule explanations supporting analyst triage
                </div>
              </div>
              {result.alert_created ? (
                <SeverityBadge value={result.severity} />
              ) : (
                <span className="badge badge-normal">No Alert Created</span>
              )}
            </div>

            {result.indicators.length === 0 ? (
              <div style={{ color: "var(--text-secondary)", fontSize: "0.9rem" }}>
                No elevated heuristic feature indicators were triggered for this flow.
              </div>
            ) : (
              <ul className="indicator-list">
                {result.indicators.map((item, index) => (
                  <li key={index} className="indicator-item">
                    {item}
                  </li>
                ))}
              </ul>
            )}

            {result.alert ? (
              <div style={{ marginTop: 16, fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                Alert <span className="mono">#{result.alert.id}</span> logged to SQLite with
                status <strong>{result.alert.status}</strong>.
              </div>
            ) : null}
          </div>
        </div>
      ) : null}
    </>
  );
}

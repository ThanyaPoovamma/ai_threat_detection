import React, { useEffect, useState } from "react";
import { Upload, Search, RefreshCw } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import StatCard from "../components/StatCard";
import SeverityBadge from "../components/SeverityBadge";
import { getTraffic, uploadCsv } from "../services/api";

export default function TrafficPage({ onDataUpdated }) {
  const [traffic, setTraffic] = useState(null);
  const [predictionFilter, setPredictionFilter] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [uploadError, setUploadError] = useState("");

  async function loadTraffic(filterVal = predictionFilter, searchVal = searchTerm) {
    setLoading(true);
    setError("");
    try {
      const data = await getTraffic({
        prediction: filterVal,
        search: searchVal,
        limit: 120,
      });
      setTraffic(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTraffic();
  }, []);

  async function handleUpload(e) {
    e.preventDefault();
    if (!selectedFile) {
      setUploadError("Please select a .csv file before uploading.");
      return;
    }
    setUploading(true);
    setUploadError("");
    setUploadResult(null);
    try {
      const res = await uploadCsv(selectedFile);
      setUploadResult(res);
      setSelectedFile(null);
      await loadTraffic();
      if (onDataUpdated) onDataUpdated();
    } catch (err) {
      setUploadError(err.message);
    } finally {
      setUploading(false);
    }
  }

  function handleFilterSubmit(e) {
    e.preventDefault();
    loadTraffic(predictionFilter, searchTerm);
  }

  const stats = traffic?.statistics;

  return (
    <>
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Batch CSV Flow Upload</div>
            <div className="card-subtitle">
              Required columns: duration_seconds, bytes_sent, bytes_received, packets,
              destination_port, failed_connections, unique_destinations, syn_packet_ratio
            </div>
          </div>
        </div>

        <form onSubmit={handleUpload} className="upload-box">
          <input
            type="file"
            accept=".csv"
            onChange={(e) => {
              setSelectedFile(e.target.files?.[0] || null);
              setUploadError("");
            }}
          />
          <button type="submit" className="btn btn-primary" disabled={uploading}>
            <Upload size={16} />
            {uploading ? "Analysing CSV..." : "Upload & Analyse CSV"}
          </button>
        </form>

        {uploadError ? (
          <div className="notice-banner error" style={{ marginTop: 12 }}>
            {uploadError}
          </div>
        ) : null}

        {uploadResult ? (
          <div className="notice-banner" style={{ marginTop: 12 }}>
            <div>
              <strong>Processed {uploadResult.filename}:</strong> {uploadResult.records_processed}{" "}
              records ({uploadResult.normal_count} normal, {uploadResult.suspicious_count}{" "}
              suspicious, {uploadResult.alerts_created} alerts logged).
            </div>
          </div>
        ) : null}
      </div>

      {stats ? (
        <div className="kpi-grid">
          <StatCard label="Stored Flows" value={stats.total_flows.toLocaleString()} />
          <StatCard label="Suspicious Flows" value={stats.suspicious_flows.toLocaleString()} />
          <StatCard label="Avg Duration (s)" value={stats.avg_duration_seconds} />
          <StatCard label="Avg Packets / Flow" value={stats.avg_packets} />
        </div>
      ) : null}

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Destination Port Distribution</div>
            <div className="card-subtitle">Top destination ports grouped by ML classification</div>
          </div>
        </div>
        <div style={{ width: "100%", height: 260 }}>
          <ResponsiveContainer>
            <BarChart data={traffic?.port_distribution || []}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2f4f" />
              <XAxis dataKey="port" stroke="#9bb0d1" />
              <YAxis stroke="#9bb0d1" allowDecimals={false} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#091224",
                  borderColor: "#1e2f4f",
                  color: "#e6eefb",
                }}
              />
              <Legend />
              <Bar dataKey="normal" stackId="a" name="Normal" fill="#06b6d4" />
              <Bar dataKey="suspicious" stackId="a" name="Suspicious" fill="#f59e0b" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Traffic Records Table</div>
            <div className="card-subtitle">
              Showing {traffic?.records?.length ?? 0} of {traffic?.total_matching ?? 0} matching
              records
            </div>
          </div>
        </div>

        <form onSubmit={handleFilterSubmit} className="toolbar" style={{ marginBottom: 16 }}>
          <div className="toolbar-group">
            <input
              type="text"
              className="input"
              style={{ width: 240 }}
              placeholder="Search flow ID, IP, or port..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
            <select
              className="select"
              style={{ width: 170 }}
              value={predictionFilter}
              onChange={(e) => {
                const next = e.target.value;
                setPredictionFilter(next);
                loadTraffic(next, searchTerm);
              }}
            >
              <option value="">All Predictions</option>
              <option value="normal">Normal</option>
              <option value="suspicious">Suspicious</option>
            </select>
            <button type="submit" className="btn btn-secondary btn-sm">
              <Search size={14} />
              Apply
            </button>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => loadTraffic(predictionFilter, searchTerm)}
          >
            <RefreshCw size={14} />
            Refresh
          </button>
        </form>

        {error ? <div className="notice-banner error">{error}</div> : null}

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Flow ID</th>
                <th>Source → Dest</th>
                <th>Port</th>
                <th>Duration (s)</th>
                <th>Bytes (Out/In)</th>
                <th>Packets</th>
                <th>SYN Ratio</th>
                <th>Prediction</th>
                <th>Risk</th>
              </tr>
            </thead>
            <tbody>
              {loading && !traffic ? (
                <tr>
                  <td colSpan={9}>Loading traffic records...</td>
                </tr>
              ) : (traffic?.records || []).length === 0 ? (
                <tr>
                  <td colSpan={9} style={{ color: "var(--text-secondary)" }}>
                    No matching traffic records found.
                  </td>
                </tr>
              ) : (
                traffic.records.map((rec) => (
                  <tr key={rec.id}>
                    <td className="mono">{rec.flow_id}</td>
                    <td className="mono">
                      {rec.source_ip} → {rec.destination_ip}
                    </td>
                    <td className="mono">{rec.destination_port}</td>
                    <td className="mono">{rec.duration_seconds}</td>
                    <td className="mono">
                      {Math.round(rec.bytes_sent).toLocaleString()} /{" "}
                      {Math.round(rec.bytes_received).toLocaleString()}
                    </td>
                    <td className="mono">{rec.packets}</td>
                    <td className="mono">{rec.syn_packet_ratio}</td>
                    <td>
                      <SeverityBadge value={rec.prediction} />
                    </td>
                    <td className="mono">{rec.risk_score}</td>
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

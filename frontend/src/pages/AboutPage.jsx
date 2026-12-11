import React from "react";

export default function AboutPage() {
  return (
    <>
      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Project Objective</div>
            <div className="card-subtitle">
              Defensive academic research prototype for network-flow anomaly analytics
            </div>
          </div>
        </div>
        <p style={{ color: "var(--text-secondary)", fontSize: "0.93rem" }}>
          The <strong>AI-Powered Network Intrusion Detection System</strong> analyses structured
          network-flow summaries using supervised (Random Forest) and unsupervised (Isolation
          Forest) machine learning models. It translates statistical predictions and transparent
          heuristic rules into Low, Medium, and High risk alerts for human analyst review.
        </p>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="card-title">System Architecture</div>
        </div>
        <div className="arch-flow">
          <div className="arch-node">React + Vite UI</div>
          <span>→</span>
          <div className="arch-node">FastAPI REST API</div>
          <span>→</span>
          <div className="arch-node">Pandas Validation &amp; Imputation</div>
          <span>→</span>
          <div className="arch-node">Random Forest + Isolation Forest</div>
          <span>→</span>
          <div className="arch-node">Risk &amp; Alert Engine</div>
          <span>→</span>
          <div className="arch-node">SQLite History</div>
        </div>
      </div>

      <div className="grid-3">
        <div className="card">
          <div className="card-title" style={{ marginBottom: 8 }}>
            Machine Learning &amp; Data
          </div>
          <p className="card-subtitle">
            Python, Scikit-learn, Pandas, NumPy, and Joblib with leak-free train/test pipelines
            and reproducible synthetic network-flow generation.
          </p>
        </div>
        <div className="card">
          <div className="card-title" style={{ marginBottom: 8 }}>
            Backend &amp; Persistence
          </div>
          <p className="card-subtitle">
            FastAPI with Pydantic schema validation, CSV batch upload validation, CORS support,
            and SQLite storage for flows and analyst-reviewable alerts.
          </p>
        </div>
        <div className="card">
          <div className="card-title" style={{ marginBottom: 8 }}>
            Frontend Analytics
          </div>
          <p className="card-subtitle">
            React, Vite, Recharts, and Lucide icons connected directly to live backend endpoints
            with zero hardcoded dashboard metrics.
          </p>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="card-title">Documented Scope &amp; Limitations</div>
        </div>
        <ul className="indicator-list">
          <li className="indicator-item">
            <strong>Synthetic Baseline Data:</strong> Default training and evaluation use a
            reproducible synthetic flow dataset. Real-world deployment requires validation on
            properly collected, representative organizational network telemetry.
          </li>
          <li className="indicator-item">
            <strong>Decision Support Only:</strong> Predictions represent statistical anomaly
            indicators requiring human verification, not confirmed security incidents.
          </li>
          <li className="indicator-item">
            <strong>Strictly Defensive Prototype:</strong> Does not perform live packet sniffing,
            active network scanning, packet injection, exploitation, or automated firewall blocking.
          </li>
          <li className="indicator-item">
            <strong>Flow-Level Visibility:</strong> Relies on 8 aggregated flow features rather
            than deep packet inspection or encrypted payload analysis.
          </li>
        </ul>
      </div>
    </>
  );
}

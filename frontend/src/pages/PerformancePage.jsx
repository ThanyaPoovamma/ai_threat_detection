import React, { useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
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
import { getModelPerformance } from "../services/api";

export default function PerformancePage() {
  const [perf, setPerf] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let mounted = true;
    getModelPerformance()
      .then((res) => {
        if (mounted) setPerf(res);
      })
      .catch((err) => {
        if (mounted) setError(err.message);
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  if (loading) return <div className="card">Loading model evaluation metrics...</div>;
  if (error) return <div className="notice-banner error">{error}</div>;
  if (!perf) return null;

  const rf = perf.random_forest || {};
  const iso = perf.isolation_forest || {};
  const cm = rf.confusion_matrix || {};

  const comparisonData = [
    {
      metric: "Accuracy",
      "Random Forest": Number(((rf.accuracy || 0) * 100).toFixed(2)),
      "Isolation Forest": Number(((iso.accuracy || 0) * 100).toFixed(2)),
    },
    {
      metric: "Precision",
      "Random Forest": Number(((rf.precision || 0) * 100).toFixed(2)),
      "Isolation Forest": Number(((iso.precision || 0) * 100).toFixed(2)),
    },
    {
      metric: "Recall",
      "Random Forest": Number(((rf.recall || 0) * 100).toFixed(2)),
      "Isolation Forest": Number(((iso.recall || 0) * 100).toFixed(2)),
    },
    {
      metric: "F1-Score",
      "Random Forest": Number(((rf.f1_score || 0) * 100).toFixed(2)),
      "Isolation Forest": Number(((iso.f1_score || 0) * 100).toFixed(2)),
    },
  ];

  const featureData = (rf.feature_importance || []).map((item) => ({
    feature: item.feature,
    importance: Number((item.importance * 100).toFixed(2)),
  }));

  return (
    <>
      <div className="notice-banner warning">
        <AlertTriangle size={18} style={{ flexShrink: 0, marginTop: 2 }} />
        <div>
          <strong>Dataset Evaluation Notice ({perf.dataset_type.toUpperCase()}):</strong>{" "}
          {perf.evaluation_disclaimer} (Train: {perf.train_samples} flows, Test:{" "}
          {perf.test_samples} flows)
        </div>
      </div>

      <div className="kpi-grid">
        <StatCard
          label="RF Accuracy"
          value={`${((rf.accuracy || 0) * 100).toFixed(2)}%`}
          helper={`ROC-AUC: ${rf.roc_auc ?? "N/A"}`}
          accentColor="var(--accent-cyan)"
        />
        <StatCard
          label="RF Precision"
          value={`${((rf.precision || 0) * 100).toFixed(2)}%`}
          helper="Positive predictive value"
        />
        <StatCard
          label="RF Recall"
          value={`${((rf.recall || 0) * 100).toFixed(2)}%`}
          helper="Suspicious flow sensitivity"
        />
        <StatCard
          label="RF F1-Score"
          value={`${((rf.f1_score || 0) * 100).toFixed(2)}%`}
          helper="Harmonic mean of precision & recall"
          accentColor="var(--status-normal)"
        />
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Random Forest Confusion Matrix</div>
              <div className="card-subtitle">
                Held-out test split ({perf.test_samples} records)
              </div>
            </div>
          </div>

          <div className="confusion-grid">
            <div className="cm-cell good">
              <div className="card-subtitle">True Normal (TN)</div>
              <div className="stat-value" style={{ marginTop: 6 }}>
                {cm.tn ?? 0}
              </div>
              <div className="stat-helper">Normal correctly classified</div>
            </div>
            <div className="cm-cell warn">
              <div className="card-subtitle">False Positive (FP)</div>
              <div className="stat-value" style={{ marginTop: 6 }}>
                {cm.fp ?? 0}
              </div>
              <div className="stat-helper">Normal flagged suspicious</div>
            </div>
            <div className="cm-cell warn">
              <div className="card-subtitle">False Negative (FN)</div>
              <div className="stat-value" style={{ marginTop: 6 }}>
                {cm.fn ?? 0}
              </div>
              <div className="stat-helper">Suspicious missed by RF</div>
            </div>
            <div className="cm-cell good">
              <div className="card-subtitle">True Suspicious (TP)</div>
              <div className="stat-value" style={{ marginTop: 6 }}>
                {cm.tp ?? 0}
              </div>
              <div className="stat-helper">Suspicious correctly flagged</div>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <div className="card-title">Model Comparison (%)</div>
              <div className="card-subtitle">
                Supervised Random Forest vs. Unsupervised Isolation Forest
              </div>
            </div>
          </div>
          <div style={{ width: "100%", height: 260 }}>
            <ResponsiveContainer>
              <BarChart data={comparisonData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2f4f" />
                <XAxis dataKey="metric" stroke="#9bb0d1" />
                <YAxis domain={[0, 100]} stroke="#9bb0d1" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#091224",
                    borderColor: "#1e2f4f",
                    color: "#e6eefb",
                  }}
                />
                <Legend />
                <Bar dataKey="Random Forest" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Isolation Forest" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div>
            <div className="card-title">Random Forest Feature Importance (%)</div>
            <div className="card-subtitle">
              Relative contribution of each network-flow feature to classification decisions
            </div>
          </div>
        </div>
        <div style={{ width: "100%", height: 290 }}>
          <ResponsiveContainer>
            <BarChart data={featureData} layout="vertical" margin={{ left: 40 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2f4f" />
              <XAxis type="number" domain={[0, "auto"]} stroke="#9bb0d1" />
              <YAxis type="category" dataKey="feature" width={150} stroke="#9bb0d1" />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#091224",
                  borderColor: "#1e2f4f",
                  color: "#e6eefb",
                }}
              />
              <Bar dataKey="importance" name="Importance (%)" fill="#06b6d4" radius={[0, 6, 6, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <div className="card-title">Detailed Comparison Table</div>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Model</th>
                <th>Learning Paradigm</th>
                <th>Accuracy</th>
                <th>Precision</th>
                <th>Recall</th>
                <th>F1-Score</th>
                <th>ROC-AUC</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Random Forest Classifier</td>
                <td>Supervised</td>
                <td className="mono">{((rf.accuracy || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{((rf.precision || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{((rf.recall || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{((rf.f1_score || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{rf.roc_auc ?? "N/A"}</td>
              </tr>
              <tr>
                <td>Isolation Forest</td>
                <td>Unsupervised Anomaly</td>
                <td className="mono">{((iso.accuracy || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{((iso.precision || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{((iso.recall || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{((iso.f1_score || 0) * 100).toFixed(2)}%</td>
                <td className="mono">{iso.roc_auc ?? "N/A"}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}

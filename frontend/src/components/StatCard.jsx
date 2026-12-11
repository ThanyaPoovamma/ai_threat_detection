import React from "react";

export default function StatCard({ label, value, helper, icon: Icon, accentColor }) {
  return (
    <div className="stat-card">
      <div className="stat-label">
        <span>{label}</span>
        {Icon ? <Icon size={17} color={accentColor || "var(--accent-cyan)"} /> : null}
      </div>
      <div className="stat-value" style={accentColor ? { color: accentColor } : undefined}>
        {value}
      </div>
      {helper ? <div className="stat-helper">{helper}</div> : null}
    </div>
  );
}

import React from "react";

export default function SeverityBadge({ value }) {
  const normalized = String(value || "").toLowerCase();
  let cls = "badge-neutral";
  if (normalized === "normal") cls = "badge-normal";
  else if (normalized === "low") cls = "badge-low";
  else if (normalized === "medium" || normalized === "suspicious") cls = "badge-medium";
  else if (normalized === "high") cls = "badge-high";

  return <span className={`badge ${cls}`}>{value}</span>;
}

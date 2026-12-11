const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json")
    ? await response.json()
    : await response.text();

  if (!response.ok) {
    const message =
      (payload && typeof payload === "object" && payload.detail) ||
      (typeof payload === "string" && payload) ||
      `Request failed with status ${response.status}`;
    throw new Error(message);
  }
  return payload;
}

export function getHealth() {
  return request("/api/health");
}

export function getMetrics() {
  return request("/api/metrics");
}

export function getTraffic({ prediction = "", search = "", limit = 100 } = {}) {
  const params = new URLSearchParams();
  if (prediction) params.set("prediction", prediction);
  if (search) params.set("search", search);
  params.set("limit", String(limit));
  return request(`/api/traffic?${params.toString()}`);
}

export function uploadCsv(file) {
  const formData = new FormData();
  formData.append("file", file);
  return request("/api/upload", {
    method: "POST",
    body: formData,
  });
}

export function detectFlow(flowPayload) {
  return request("/api/detect", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(flowPayload),
  });
}

export function getAlerts({ severity = "All", status = "All", limit = 100 } = {}) {
  const params = new URLSearchParams();
  if (severity && severity !== "All") params.set("severity", severity);
  if (status && status !== "All") params.set("status", status);
  params.set("limit", String(limit));
  return request(`/api/alerts?${params.toString()}`);
}

export function updateAlertStatus(alertId, status) {
  return request(`/api/alerts/${alertId}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ status }),
  });
}

export function getModelPerformance() {
  return request("/api/model/performance");
}

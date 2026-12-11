# Limitations and Ethical Scope

## 1. Academic Prototype Status

This application is an **academic research and educational prototype**, not a production-grade Intrusion Prevention System (IPS) or Security Operations Center (SOC) platform.

## 2. Dataset Limitations

- **Synthetic Data Baseline:** The default `data/sample_network_flows.csv` dataset is synthetically generated to remain reproducible, lightweight, and dependency-free.
- **No Real-World Generalization Guarantee:** High accuracy or F1-score on synthetic data reflects separability within the synthetic generator's distributions and **must not** be interpreted as validated performance against real enterprise threats or zero-day attacks.
- **Public Dataset Integration:** To evaluate on real benchmark datasets (e.g., a subset of CIC-IDS2017), features must first be mapped cleanly to the 8 expected flow attributes and re-trained with careful drift/leakage checks.

## 3. Detection & Operational Limitations

- **Statistical Indicators, Not Proof:** Flagged flows are statistical anomalies or pattern matches requiring human analyst verification. False positives (benign bursts, software updates, health probes) and false negatives (low-and-slow evasion) are expected.
- **Aggregated Flow Features Only:** The system inspects 8 numerical summary attributes per flow and does not perform deep packet inspection (DPI), payload decoding, or TLS metadata fingerprinting.
- **No Live Network Capture:** Flows are analyzed via REST API (`POST /api/detect`) or CSV batch upload (`POST /api/upload`), not passive/inline NIC sniffing.

## 4. Safety and Ethical Guardrails

By design, this project **excludes**:

- Active network scanning or port enumeration
- Packet injection, traffic replay, or exploitation utilities
- Automated firewall blocking or traffic disruption
- Unauthorized network monitoring

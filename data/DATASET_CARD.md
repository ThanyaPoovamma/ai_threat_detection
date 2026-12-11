# Dataset Card: `sample_network_flows.csv`

## 1. Provenance and Nature of Data

- **Source:** Reproducibly generated synthetic network-flow dataset (`models/train.py::generate_synthetic_network_flows`, `random_state=42`).
- **Why Synthetic Data Was Used:** Public benchmark PCAP/flow archives such as CIC-IDS2017 are large multi-gigabyte downloads requiring external mirroring and licensing verification. To ensure this academic prototype runs deterministically offline and remains lightweight for GitHub, a reproducible synthetic dataset inspired by CIC-IDS2017 flow semantics is included.
- **Important Notice:** **These records are synthetic approximations and must never be presented as real captured production network traffic.**

## 2. Dataset Size and Class Distribution

- **Total Records:** 1,000 synthetic flow rows
- **Normal Flows (`normal`):** 750 records (75.0%) covering web browsing (HTTP/HTTPS), DNS/NTP queries, routine SSH/database sessions, and software updates.
- **Suspicious Flows (`suspicious`):** 250 records (25.0%) covering synthetic port-probing bursts, failed-authentication patterns, SYN-burst patterns, and asymmetric outbound transfers, with intentional boundary overlap (~4–5%) to avoid unrealistic trivial separability.

## 3. Feature Definitions

| Column | Type | Valid Range / Values | Description |
| :--- | :--- | :--- | :--- |
| `flow_id` | string | `FLW-00001`.. | Unique synthetic flow identifier (metadata, not an ML feature) |
| `timestamp` | ISO-8601 | UTC timestamp | Synthetic event timestamp (metadata, not an ML feature) |
| `source_ip` | string | RFC 1918 / RFC 5737 | Synthetic source IP address (metadata, not an ML feature) |
| `destination_ip` | string | RFC 1918 / RFC 5737 | Synthetic destination IP address (metadata, not an ML feature) |
| `protocol` | string | `TCP`, `UDP` | Transport protocol label (metadata) |
| `duration_seconds` | float | `>= 0.0` | Total duration of the flow in seconds |
| `bytes_sent` | float | `>= 0.0` | Bytes sent from source to destination |
| `bytes_received` | float | `>= 0.0` | Bytes received from destination |
| `packets` | float | `>= 1.0` | Total packet count in the flow |
| `destination_port` | int | `1` to `65535` | Destination service port |
| `failed_connections` | float | `>= 0.0` | Count of failed connection attempts associated with the flow |
| `unique_destinations` | float | `>= 1.0` | Number of distinct destination hosts contacted |
| `syn_packet_ratio` | float | `0.0` to `1.0` | Fraction of packets carrying the TCP SYN flag |
| `label` | string | `normal`, `suspicious` | Ground-truth synthetic class label |

## 4. Leakage Prevention & Limitations

- Identifiers (`flow_id`, `timestamp`, `source_ip`, `destination_ip`) are excluded from ML training features to avoid memorizing arbitrary IDs or IP ranges.
- Train/test splitting (80/20 stratified) occurs **before** median imputation and standard scaling.
- Models trained on this synthetic dataset should not be assumed to generalize to real enterprise traffic without retraining and validation on real, representative network telemetry.

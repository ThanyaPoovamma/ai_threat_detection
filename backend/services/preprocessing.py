"""Data validation, preprocessing, and transparent indicator extraction."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import numpy as np
import pandas as pd

FEATURE_COLUMNS: list[str] = [
    "duration_seconds",
    "bytes_sent",
    "bytes_received",
    "packets",
    "destination_port",
    "failed_connections",
    "unique_destinations",
    "syn_packet_ratio",
]

METADATA_COLUMNS: list[str] = [
    "flow_id",
    "timestamp",
    "source_ip",
    "destination_ip",
    "protocol",
]

LABEL_COLUMN = "label"
VALID_LABELS = {"normal": 0, "suspicious": 1}

SENSITIVE_PORTS = {21, 22, 23, 445, 1433, 3306, 3389, 5900}

# Domain validation bounds: (min_value, max_value_or_None)
FEATURE_BOUNDS: dict[str, tuple[float, float | None]] = {
    "duration_seconds": (0.0, None),
    "bytes_sent": (0.0, None),
    "bytes_received": (0.0, None),
    "packets": (1.0, None),
    "destination_port": (1.0, 65535.0),
    "failed_connections": (0.0, None),
    "unique_destinations": (1.0, None),
    "syn_packet_ratio": (0.0, 1.0),
}


def validate_and_prepare_dataframe(
    df: pd.DataFrame,
    require_label: bool = False,
    allow_missing_imputation: bool = True,
) -> tuple[pd.DataFrame, pd.Series | None, pd.DataFrame]:
    """Validate network-flow DataFrame and separate features, optional labels, and metadata.

    Raises ValueError with an actionable message if required columns are missing,
    non-numeric text is supplied in numeric columns, or domain constraints fail.
    """
    if df is None or df.empty:
        raise ValueError("Input dataset is empty. Provide at least one flow record.")

    cleaned = df.copy()
    cleaned.columns = [str(col).strip() for col in cleaned.columns]

    missing_cols = [col for col in FEATURE_COLUMNS if col not in cleaned.columns]
    if missing_cols:
        raise ValueError(
            f"Missing required feature columns: {', '.join(missing_cols)}"
        )

    if require_label and LABEL_COLUMN not in cleaned.columns:
        raise ValueError(f"Missing required target column: '{LABEL_COLUMN}'")

    features = pd.DataFrame(index=cleaned.index)
    for col in FEATURE_COLUMNS:
        raw_series = cleaned[col]
        numeric_series = pd.to_numeric(raw_series, errors="coerce")

        # Reject non-empty strings that could not be parsed as numbers
        was_present = raw_series.notna() & (raw_series.astype(str).str.strip() != "")
        invalid_mask = was_present & numeric_series.isna()
        if invalid_mask.any():
            bad_examples = raw_series[invalid_mask].astype(str).head(3).tolist()
            raise ValueError(
                f"Column '{col}' contains non-numeric values: {bad_examples}"
            )

        if not allow_missing_imputation and numeric_series.isna().any():
            raise ValueError(f"Column '{col}' contains missing values.")

        min_val, max_val = FEATURE_BOUNDS[col]
        valid_vals = numeric_series.dropna()
        if (valid_vals < min_val).any():
            raise ValueError(
                f"Column '{col}' contains values below minimum allowed ({min_val})."
            )
        if max_val is not None and (valid_vals > max_val).any():
            raise ValueError(
                f"Column '{col}' contains values above maximum allowed ({max_val})."
            )

        features[col] = numeric_series.astype(float)

    if features.isna().all(axis=1).any():
        raise ValueError("One or more rows have no valid numeric feature values.")

    if features.isna().all(axis=0).any():
        empty_cols = [c for c in FEATURE_COLUMNS if features[c].isna().all()]
        raise ValueError(
            f"Columns contain only missing values and cannot be imputed: {', '.join(empty_cols)}"
        )

    labels: pd.Series | None = None
    if LABEL_COLUMN in cleaned.columns:
        raw_labels = cleaned[LABEL_COLUMN].astype(str).str.strip().str.lower()
        mapped: list[int] = []
        for idx, val in raw_labels.items():
            if val in VALID_LABELS:
                mapped.append(VALID_LABELS[val])
            elif val in {"0", "1"}:
                mapped.append(int(val))
            else:
                if require_label:
                    raise ValueError(
                        f"Invalid label '{cleaned.loc[idx, LABEL_COLUMN]}' at row {idx}. "
                        "Expected 'normal' or 'suspicious'."
                    )
                mapped.append(-1)
        if require_label or not any(v == -1 for v in mapped):
            labels = pd.Series(mapped, index=cleaned.index, name=LABEL_COLUMN)

    metadata = pd.DataFrame(index=cleaned.index)
    now_iso = datetime.now(timezone.utc).isoformat()
    metadata["flow_id"] = (
        cleaned["flow_id"].fillna("").astype(str).str.strip()
        if "flow_id" in cleaned.columns
        else [f"FLW-{i + 1:05d}" for i in range(len(cleaned))]
    )
    metadata["flow_id"] = metadata["flow_id"].replace("", pd.NA).fillna(
        pd.Series([f"FLW-{i + 1:05d}" for i in range(len(cleaned))], index=cleaned.index)
    )
    metadata["timestamp"] = (
        cleaned["timestamp"].fillna(now_iso).astype(str)
        if "timestamp" in cleaned.columns
        else now_iso
    )
    metadata["source_ip"] = (
        cleaned["source_ip"].fillna("192.0.2.10").astype(str)
        if "source_ip" in cleaned.columns
        else "192.0.2.10"
    )
    metadata["destination_ip"] = (
        cleaned["destination_ip"].fillna("198.51.100.20").astype(str)
        if "destination_ip" in cleaned.columns
        else "198.51.100.20"
    )
    metadata["protocol"] = (
        cleaned["protocol"].fillna("TCP").astype(str).str.upper()
        if "protocol" in cleaned.columns
        else "TCP"
    )

    return features, labels, metadata


def prepare_single_flow(flow: dict[str, Any]) -> pd.DataFrame:
    """Convert a single flow dictionary into a validated 1-row feature DataFrame."""
    row_df = pd.DataFrame([flow])
    features, _, _ = validate_and_prepare_dataframe(
        row_df, require_label=False, allow_missing_imputation=True
    )
    return features


def extract_feature_indicators(flow: dict[str, Any]) -> list[str]:
    """Generate transparent, human-readable heuristic indicators for a flow record."""
    indicators: list[str] = []

    syn_ratio = float(flow.get("syn_packet_ratio", 0.0) or 0.0)
    failed = float(flow.get("failed_connections", 0.0) or 0.0)
    unique_dest = float(flow.get("unique_destinations", 1.0) or 1.0)
    dest_port = int(float(flow.get("destination_port", 0) or 0))
    bytes_sent = float(flow.get("bytes_sent", 0.0) or 0.0)
    bytes_received = float(flow.get("bytes_received", 0.0) or 0.0)
    duration = float(flow.get("duration_seconds", 0.0) or 0.0)
    packets = float(flow.get("packets", 1.0) or 1.0)

    if syn_ratio >= 0.65:
        indicators.append(
            f"Elevated SYN packet ratio ({syn_ratio:.2f}) suggesting half-open connection bursts"
        )
    if failed >= 5:
        indicators.append(
            f"Multiple failed connection attempts ({int(failed)})"
        )
    if unique_dest >= 12:
        indicators.append(
            f"High unique destination count ({int(unique_dest)}) indicating broad probing pattern"
        )
    if dest_port in SENSITIVE_PORTS and (failed >= 3 or syn_ratio >= 0.45):
        indicators.append(
            f"Activity targeting sensitive service port {dest_port} with elevated failures or SYN ratio"
        )
    if bytes_sent >= 250_000 and bytes_sent > max(bytes_received, 1.0) * 8:
        indicators.append(
            f"Asymmetric outbound transfer ({int(bytes_sent):,} B sent vs {int(bytes_received):,} B received)"
        )
    if duration <= 1.5 and packets >= 50:
        indicators.append(
            f"High packet burst ({int(packets)} packets in {duration:.2f}s)"
        )

    return indicators

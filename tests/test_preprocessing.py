"""Automated tests for data preprocessing and CSV validation."""

from __future__ import annotations

import pandas as pd
import pytest

from backend.services.preprocessing import (
    FEATURE_COLUMNS,
    extract_feature_indicators,
    validate_and_prepare_dataframe,
)


def _make_valid_df() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "flow_id": "FLW-001",
                "duration_seconds": 1.25,
                "bytes_sent": 1500,
                "bytes_received": 8200,
                "packets": 18,
                "destination_port": 443,
                "failed_connections": 0,
                "unique_destinations": 2,
                "syn_packet_ratio": 0.12,
                "label": "normal",
            },
            {
                "flow_id": "FLW-002",
                "duration_seconds": 0.35,
                "bytes_sent": 900,
                "bytes_received": 120,
                "packets": 22,
                "destination_port": 22,
                "failed_connections": 12,
                "unique_destinations": 25,
                "syn_packet_ratio": 0.85,
                "label": "suspicious",
            },
        ]
    )


def test_valid_dataframe_passes_validation() -> None:
    df = _make_valid_df()
    X, y, meta = validate_and_prepare_dataframe(df, require_label=True)

    assert list(X.columns) == FEATURE_COLUMNS
    assert len(X) == 2
    assert y.tolist() == [0, 1]
    assert list(meta["flow_id"]) == ["FLW-001", "FLW-002"]


def test_missing_values_allowed_for_imputation() -> None:
    df = _make_valid_df()
    df.loc[0, "bytes_sent"] = None

    X, _, _ = validate_and_prepare_dataframe(
        df, require_label=False, allow_missing_imputation=True
    )
    assert pd.isna(X.loc[0, "bytes_sent"])

    with pytest.raises(ValueError, match="missing values"):
        validate_and_prepare_dataframe(
            df, require_label=False, allow_missing_imputation=False
        )


def test_missing_required_column_raises_error() -> None:
    df = _make_valid_df().drop(columns=["syn_packet_ratio"])
    with pytest.raises(ValueError, match="Missing required feature columns"):
        validate_and_prepare_dataframe(df)


def test_non_numeric_value_raises_error() -> None:
    df = _make_valid_df()
    df["destination_port"] = df["destination_port"].astype(object)
    df.loc[1, "destination_port"] = "invalid_port"

    with pytest.raises(ValueError, match="non-numeric"):
        validate_and_prepare_dataframe(df)


def test_out_of_range_values_raise_error() -> None:
    df = _make_valid_df()
    df.loc[0, "syn_packet_ratio"] = 1.4

    with pytest.raises(ValueError, match="above maximum allowed"):
        validate_and_prepare_dataframe(df)


def test_empty_dataframe_raises_error() -> None:
    with pytest.raises(ValueError, match="empty"):
        validate_and_prepare_dataframe(pd.DataFrame())


def test_extract_feature_indicators_flags_suspicious_patterns() -> None:
    indicators = extract_feature_indicators(
        {
            "duration_seconds": 0.4,
            "bytes_sent": 1000,
            "bytes_received": 100,
            "packets": 60,
            "destination_port": 22,
            "failed_connections": 10,
            "unique_destinations": 20,
            "syn_packet_ratio": 0.85,
        }
    )
    assert len(indicators) >= 4

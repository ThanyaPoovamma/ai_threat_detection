"""Model loading, caching, and performance metadata service."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib

from backend.config import settings


class ModelService:
    """Manages trained scikit-learn pipelines and saved evaluation metrics."""

    def __init__(self, model_dir: Path | None = None) -> None:
        self.model_dir = model_dir or settings.MODEL_DIR
        self._rf_pipeline: Any = None
        self._if_pipeline: Any = None
        self._metrics: dict[str, Any] | None = None

    @property
    def rf_path(self) -> Path:
        return self.model_dir / "rf_pipeline.joblib"

    @property
    def if_path(self) -> Path:
        return self.model_dir / "if_pipeline.joblib"

    @property
    def metrics_path(self) -> Path:
        return self.model_dir / "model_metrics.json"

    def is_loaded(self) -> bool:
        return self._rf_pipeline is not None and self._if_pipeline is not None

    def artifacts_exist(self) -> bool:
        return self.rf_path.is_file() and self.if_path.is_file()

    def load_models(self, force_reload: bool = False) -> None:
        """Load Random Forest and Isolation Forest pipelines from disk."""
        if self.is_loaded() and not force_reload:
            return
        if not self.artifacts_exist():
            raise FileNotFoundError(
                f"Trained model artifacts not found in '{self.model_dir}'. "
                "Run 'python models/train.py' first."
            )
        self._rf_pipeline = joblib.load(self.rf_path)
        self._if_pipeline = joblib.load(self.if_path)
        if self.metrics_path.is_file():
            self._metrics = json.loads(self.metrics_path.read_text(encoding="utf-8"))

    def get_pipelines(self) -> tuple[Any, Any]:
        """Return loaded (rf_pipeline, if_pipeline), loading on demand."""
        if not self.is_loaded():
            self.load_models()
        return self._rf_pipeline, self._if_pipeline

    def get_performance_metrics(self) -> dict[str, Any]:
        """Return saved evaluation metrics JSON from disk."""
        if self._metrics is None and self.metrics_path.is_file():
            self._metrics = json.loads(self.metrics_path.read_text(encoding="utf-8"))
        if self._metrics is None:
            raise FileNotFoundError(
                f"Model metrics file not found at '{self.metrics_path}'. "
                "Run 'python models/train.py' first."
            )
        return self._metrics


model_service = ModelService()

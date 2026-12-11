# Machine Learning Methodology

## 1. Problem Formulation

Network-flow intrusion analytics is framed as a **defensive binary classification and anomaly-scoring problem**:

- **Input:** 8 numerical flow-level features (`duration_seconds`, `bytes_sent`, `bytes_received`, `packets`, `destination_port`, `failed_connections`, `unique_destinations`, `syn_packet_ratio`).
- **Output:** `normal` vs. `suspicious` indicator label, supervised confidence probability, unsupervised anomaly score, combined `0–100` risk score, severity (`Low`, `Medium`, `High`), and transparent feature indicators.

## 2. Leak-Free Preprocessing Pipeline

To prevent data leakage between training and evaluation:

1. Metadata columns (`flow_id`, `timestamp`, `source_ip`, `destination_ip`, `protocol`) are excluded from ML feature vectors.
2. `train_test_split` (80% train / 20% test, stratified by `label`, `random_state=42`) is performed **before** fitting any preprocessing transformer.
3. Both models wrap `SimpleImputer(strategy="median")` and `StandardScaler()` inside a `scikit-learn` `Pipeline`, ensuring imputation medians and scaling statistics are learned strictly from the training fold.

## 3. Models Implemented

### A. Random Forest Classifier (Supervised Baseline)

- `RandomForestClassifier(n_estimators=150, max_depth=12, min_samples_leaf=2, class_weight="balanced", random_state=42)`
- Learns non-linear combinations of flow attributes from labeled training examples.
- Outputs class probability `P(suspicious)` via `predict_proba` and normalized feature importances (`Gini` importance).

### B. Isolation Forest (Unsupervised Anomaly Detection)

- `IsolationForest(n_estimators=150, contamination=..., random_state=42)`
- Fit strictly on `X_train` **without** target labels `y_train`.
- Identifies flows that isolate quickly in random feature partitions.
- Raw `decision_function` scores are converted via a monotonic logistic mapping `1 / (1 + exp(4 * d))` into `[0, 1]` so values above `0.5` correspond to outlier predictions (`predict == -1`).

## 4. Risk Categorisation & Alert Rules

- **Weighted Risk Score:** `risk_score = (0.70 * rf_probability + 0.30 * if_anomaly_score) * 100`
- **Severity Tiers:**
  - **High:** `risk_score >= 75` or (`rf_probability >= 0.80` and `if_is_anomaly`)
  - **Medium:** `45 <= risk_score < 75`
  - **Low:** `risk_score < 45`
- **Alert Trigger:** An alert is logged to SQLite whenever `prediction == "suspicious"` OR `if_is_anomaly == True`.
- **Explainability:** Transparent rule checks surface specific attributes (high SYN ratio, repeated failed connections, wide destination spread, sensitive administrative ports, asymmetric outbound byte volume, or short-duration packet bursts).

## 5. Evaluation Metrics

Both models are evaluated on the held-out 20% test split using:

- Accuracy
- Precision
- Recall
- F1-Score
- Confusion Matrix (`TN`, `FP`, `FN`, `TP`)
- ROC-AUC (using `rf_probability` for Random Forest and `-decision_function` for Isolation Forest)

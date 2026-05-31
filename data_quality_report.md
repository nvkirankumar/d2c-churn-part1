# Data Quality Report – D2C Customer Churn Dataset
**Snapshot Date:** 2025-09-30
**Report Generated:** 2026-05-20

---

## 1. Dataset Summary

| File | Rows | Columns | Key Issues |
|------|------|---------|------------|
| customers.csv | 2,400 | 9 | loyalty_tier ~1,386 nulls, skin_type ~401 nulls |
| orders.csv (raw) | 10,009 | 10 | 12 _DUP order_ids, 1872 post-snapshot rows, ~80 rating nulls, gross_amount outliers |
| support_tickets.csv | 1,921 | 8 | 0 columns with nulls |
| web_events_snapshot.csv | 2,400 | 10 | One row per customer (snapshot), no nulls detected |
| churn_labels.csv | 2,400 | 4 | No nulls; churn rate = 46.96% |
| rfm_modeling_snapshot.csv | 2,400 | 29 | Pre-built feature table; some loyalty_tier nulls carried from customers |
| intervention_history.csv | 2,400 | 5 | No nulls detected |

---

## 2. Missing Values

### 2.1 customers.csv
| Column | Null Count | Null % |
|--------|-----------|--------|
| loyalty_tier | 1,386 | 57.75% |
| skin_type | 401 | 16.71% |

### 2.2 orders.csv (raw)
| Column | Null Count | Null % |
|--------|-----------|--------|
| rating | 80 | 0.80% |

### 2.3 support_tickets.csv
_No missing values detected._

### 2.4 web_events_snapshot.csv
_No missing values detected._

### 2.5 churn_labels.csv
_No missing values detected._

### 2.6 rfm_modeling_snapshot.csv
| Column | Null Count | Null % |
|--------|-----------|--------|
| loyalty_tier | 1,386 | 57.75% |

### 2.7 intervention_history.csv
_No missing values detected._

---

## 3. Duplicate Records (_DUP Detection in orders.csv)

- **Total order_id values ending in `_DUP`:** 12
- These records appear to be duplicate copies of existing orders with a `_DUP` suffix appended to the order_id.
- Affected customers: 11

**Recommendation:** Remove all rows where `order_id` ends with `_DUP` before feature engineering. Retain only canonical (non-DUP) records to avoid inflating order counts and monetary values.

---

## 4. Outlier Analysis – gross_amount

| Statistic | Value (₹) |
|-----------|-----------|
| Minimum | 149.00 |
| Maximum | 24,789.38 |
| Mean | 752.02 |
| 95th Percentile | 1,685.91 |
| 99th Percentile | 2,342.97 |
| Q1 | 431.83 |
| Q3 | 922.91 |
| IQR | 491.08 |
| Upper IQR Fence (Q3 + 1.5×IQR) | 1,659.53 |
| Outliers above upper fence | 429 |

**Recommended Treatment:**
- Apply winsorisation (cap at 99th percentile ≈ ₹2,343) for aggregate monetary features.
- Alternatively, log-transform `gross_amount` before feeding into tree-based or linear models.
- Extreme values (up to ₹24,789) likely represent bulk/gift purchases and are plausible, but skew mean-based aggregations.

---

## 5. Post-Snapshot Data (Temporal Leakage Risk)

- **Orders with `order_date` > 2025-09-30:** 1,872 rows
- **Unique customers affected:** 1,273
- These rows represent purchases that occurred **after the snapshot date** and fall within the churn label window (2025-10-01 to 2025-11-29).

**Impact:** Including these rows as model features would constitute **target leakage** — the model would be given information about future behaviour that directly determines the churn label. All post-snapshot rows must be excluded from any feature computation.

---

## 6. Join Integrity

| Dataset | Matched to customers.csv | Unmatched (orphan IDs) |
|---------|--------------------------|------------------------|
| orders.csv (valid) | 2,400 unique customers | 0 |
| support_tickets.csv | 1,247 unique customers | 0 |
| web_events_snapshot.csv | 2,400 unique customers | 0 |

| Perspective | Count |
|-------------|-------|
| Customers with **no valid orders** | 0 |
| Customers with **no support tickets** | 1,153 |
| Customers with **no web event record** | 0 |

**Churn rate for customers with no valid orders:** 0.0%
**Recommendation:** Customers with no order history are strong churn candidates. Impute order-based features (frequency, recency, monetary) to 0 / maximum recency for these customers.

---

## 7. Recommended Treatments Summary

| Issue | Recommended Treatment |
|-------|----------------------|
| `_DUP` order_ids | Remove all rows where `order_id` ends in `_DUP` |
| Post-snapshot orders | Filter `order_date <= 2025-09-30` before any feature computation |
| `loyalty_tier` nulls (1,386) | Encode as separate category "No Tier"; do not impute with mode |
| `skin_type` nulls (401) | Encode as "Unknown"; low signal for churn, may be dropped |
| `rating` nulls (80) | Impute with per-category median or treat as "no rating" indicator |
| `gross_amount` outliers (429 rows) | Winsorise at 99th percentile or log-transform |
| Customers with no orders | Impute recency=max, frequency=0, monetary=0 |

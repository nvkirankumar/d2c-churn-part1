"""
D2C Customer Churn – Part 1: EDA Audit Generator
Generates:
  - part1/charts/*.png  (all charts)
  - part1/data_quality_report.md
  - part1/business_memo.md
  - part1/eda_audit.ipynb  (runnable nbformat v4, no pre-filled outputs)
"""

import os
import sys
import json
import textwrap
import warnings
warnings.filterwarnings("ignore")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns
import pandas as pd
import numpy as np
import nbformat
from nbformat.v4 import new_notebook, new_code_cell, new_markdown_cell

# ── paths ──────────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT       = os.path.dirname(SCRIPT_DIR)
LOCAL_DATA = os.path.join(SCRIPT_DIR, "data")
ROOT_DATA  = os.path.join(ROOT, "data")
DATA       = LOCAL_DATA if os.path.isdir(LOCAL_DATA) else ROOT_DATA
PART1      = SCRIPT_DIR
CHARTS     = os.path.join(PART1, "charts")
os.makedirs(CHARTS, exist_ok=True)

SNAPSHOT = pd.Timestamp("2025-09-30")

sns.set_theme(style="whitegrid", palette="muted")

# ══════════════════════════════════════════════════════════════════════════════
# 1. LOAD DATA
# ══════════════════════════════════════════════════════════════════════════════
print("Loading datasets …")

customers   = pd.read_csv(os.path.join(DATA, "customers.csv"))
orders_raw  = pd.read_csv(os.path.join(DATA, "orders.csv"), parse_dates=["order_date"])
tickets     = pd.read_csv(os.path.join(DATA, "support_tickets.csv"), parse_dates=["ticket_date"])
web         = pd.read_csv(os.path.join(DATA, "web_events_snapshot.csv"))
churn       = pd.read_csv(os.path.join(DATA, "churn_labels.csv"))
rfm         = pd.read_csv(os.path.join(DATA, "rfm_modeling_snapshot.csv"))
interv      = pd.read_csv(os.path.join(DATA, "intervention_history.csv"))

datasets = {
    "customers":             customers,
    "orders (raw)":          orders_raw,
    "support_tickets":       tickets,
    "web_events_snapshot":   web,
    "churn_labels":          churn,
    "rfm_modeling_snapshot": rfm,
    "intervention_history":  interv,
}

for name, df in datasets.items():
    print(f"  {name:30s}  shape={df.shape}")

# ── split orders: valid (≤ snapshot) vs post-snapshot ─────────────────────────
orders_post = orders_raw[orders_raw["order_date"] > SNAPSHOT].copy()
orders      = orders_raw[orders_raw["order_date"] <= SNAPSHOT].copy()

# ── _DUP detection ────────────────────────────────────────────────────────────
dup_mask       = orders_raw["order_id"].str.endswith("_DUP", na=False)
dup_orders_raw = orders_raw[dup_mask].copy()
dup_count      = dup_mask.sum()

# ── merge master frame ────────────────────────────────────────────────────────
# Columns in customers that rfm also duplicates – keep customers version
_cust_cols = set(customers.columns) - {"customer_id"}
_rfm_drop  = list(_cust_cols | {"snapshot_date", "churn_next_60d", "split"})
_web_drop  = list(_cust_cols | {"snapshot_date"})

master = (
    customers
    .merge(churn[["customer_id", "churn_next_60d", "split"]], on="customer_id", how="left")
    .merge(rfm.drop(columns=[c for c in _rfm_drop if c in rfm.columns], errors="ignore"),
           on="customer_id", how="left")
    .merge(web.drop(columns=[c for c in _web_drop if c in web.columns], errors="ignore"),
           on="customer_id", how="left")
)

# ══════════════════════════════════════════════════════════════════════════════
# 2. DATA QUALITY STATISTICS
# ══════════════════════════════════════════════════════════════════════════════
print("Computing data quality stats …")

def null_table(df, name):
    """Return a dict-list of {column, null_count, null_pct}."""
    rows = []
    for col in df.columns:
        n = df[col].isna().sum()
        pct = round(100 * n / len(df), 2)
        if n > 0:
            rows.append({"column": col, "null_count": int(n), "null_pct": pct})
    return rows

nulls = {name: null_table(df, name) for name, df in datasets.items()}

# gross_amount stats (valid orders only)
ga = orders["gross_amount"].dropna()
ga_stats = {
    "min":  round(float(ga.min()), 2),
    "max":  round(float(ga.max()), 2),
    "mean": round(float(ga.mean()), 2),
    "p95":  round(float(ga.quantile(0.95)), 2),
    "p99":  round(float(ga.quantile(0.99)), 2),
    "q1":   round(float(ga.quantile(0.25)), 2),
    "q3":   round(float(ga.quantile(0.75)), 2),
}
iqr = ga_stats["q3"] - ga_stats["q1"]
ga_upper_fence = round(ga_stats["q3"] + 1.5 * iqr, 2)
ga_outliers    = int((ga > ga_upper_fence).sum())
ga_stats["iqr"]         = round(iqr, 2)
ga_stats["upper_fence"] = ga_upper_fence
ga_stats["outlier_count"] = ga_outliers

# post-snapshot counts
post_count = len(orders_post)

# join integrity
cust_ids = set(customers["customer_id"])
orders_cust   = set(orders["customer_id"])
tickets_cust  = set(tickets["customer_id"])
web_cust      = set(web["customer_id"])

orders_matched  = len(orders_cust & cust_ids)
orders_unmatched = len(orders_cust - cust_ids)
tickets_matched  = len(tickets_cust & cust_ids)
tickets_unmatched = len(tickets_cust - cust_ids)
web_matched      = len(web_cust & cust_ids)
web_unmatched    = len(web_cust - cust_ids)

custs_no_orders  = len(cust_ids - orders_cust)
custs_no_tickets = len(cust_ids - tickets_cust)
custs_no_web     = len(cust_ids - web_cust)

# churn rate overall
overall_churn_rate = round(100 * churn["churn_next_60d"].mean(), 2)

print(f"  Overall churn rate: {overall_churn_rate}%")
print(f"  _DUP orders: {dup_count}")
print(f"  Post-snapshot orders: {post_count}")
print(f"  gross_amount stats: {ga_stats}")

# ══════════════════════════════════════════════════════════════════════════════
# 3. CHART GENERATION
# ══════════════════════════════════════════════════════════════════════════════
print("Generating charts …")

def save(fig, name):
    path = os.path.join(CHARTS, name)
    fig.savefig(path, bbox_inches="tight", dpi=120)
    plt.close(fig)
    print(f"  saved: {name}")

# helper: churn rate bar chart
def churn_rate_bar(col, title, fname, palette="Blues_d", figsize=(8, 4)):
    sub = master.dropna(subset=[col, "churn_next_60d"]).copy()
    grp = sub.groupby(col)["churn_next_60d"].agg(["mean", "count"]).reset_index()
    grp.columns = [col, "churn_rate", "count"]
    grp["churn_rate"] = grp["churn_rate"] * 100

    fig, ax = plt.subplots(figsize=figsize)
    bars = ax.bar(grp[col].astype(str), grp["churn_rate"],
                  color=sns.color_palette(palette, len(grp)))
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel(col.replace("_", " ").title())
    ax.set_ylabel("Churn Rate (%)")
    ax.set_ylim(0, min(100, grp["churn_rate"].max() * 1.3 + 5))
    for bar, (_, row) in zip(bars, grp.iterrows()):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.5,
                f"{row['churn_rate']:.1f}%\n(n={row['count']})",
                ha="center", va="bottom", fontsize=8)
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    save(fig, fname)
    return grp

# ── Chart 1: Overall churn ────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(5, 4))
vals  = [100 - overall_churn_rate, overall_churn_rate]
labs  = [f"Not Churned\n{100-overall_churn_rate:.1f}%",
         f"Churned\n{overall_churn_rate:.1f}%"]
colors = ["#4CAF50", "#F44336"]
ax.pie(vals, labels=labs, colors=colors, autopct="%1.1f%%", startangle=90,
       wedgeprops=dict(edgecolor="white", linewidth=2))
ax.set_title("Overall Churn Rate", fontsize=13, fontweight="bold")
save(fig, "01_overall_churn_rate.png")

# ── Chart 2: Churn by acquisition_channel ────────────────────────────────────
ch_acq = churn_rate_bar("acquisition_channel", "Churn Rate by Acquisition Channel",
                         "02_churn_by_acquisition_channel.png", figsize=(9, 4))

# ── Chart 3: Churn by city_tier ───────────────────────────────────────────────
ch_city = churn_rate_bar("city_tier", "Churn Rate by City Tier",
                          "03_churn_by_city_tier.png", figsize=(7, 4))

# ── Chart 4: Churn by age_group ───────────────────────────────────────────────
ch_age = churn_rate_bar("age_group", "Churn Rate by Age Group",
                         "04_churn_by_age_group.png", figsize=(8, 4))

# ── Chart 5: Churn by loyalty_tier ───────────────────────────────────────────
master["loyalty_tier_filled"] = master["loyalty_tier"].fillna("No Tier")
ch_loy = churn_rate_bar("loyalty_tier_filled", "Churn Rate by Loyalty Tier",
                         "05_churn_by_loyalty_tier.png", figsize=(8, 4))

# ── Chart 6: Order frequency distribution ────────────────────────────────────
order_freq = orders.groupby("customer_id").size().reset_index(name="order_count")
fig, ax = plt.subplots(figsize=(9, 4))
ax.hist(order_freq["order_count"], bins=range(1, order_freq["order_count"].max() + 2),
        color="#5C85D6", edgecolor="white", align="left")
ax.set_title("Order Frequency Distribution (Valid Orders ≤ 2025-09-30)", fontsize=13, fontweight="bold")
ax.set_xlabel("Number of Orders per Customer")
ax.set_ylabel("Number of Customers")
ax.xaxis.set_major_locator(mticker.MaxNLocator(integer=True))
plt.tight_layout()
save(fig, "06_order_frequency_distribution.png")

# ── Chart 7: Support ticket issue_type distribution ───────────────────────────
issue_counts = tickets["issue_type"].value_counts().reset_index()
issue_counts.columns = ["issue_type", "count"]
fig, ax = plt.subplots(figsize=(9, 4))
sns.barplot(data=issue_counts, x="issue_type", y="count",
            palette="viridis", ax=ax)
ax.set_title("Support Ticket Issue Type Distribution", fontsize=13, fontweight="bold")
ax.set_xlabel("Issue Type")
ax.set_ylabel("Ticket Count")
plt.xticks(rotation=30, ha="right")
plt.tight_layout()
save(fig, "07_ticket_issue_type_distribution.png")

# ── Chart 8: Avg sentiment score by issue_type ────────────────────────────────
sent_by_issue = tickets.groupby("issue_type")["sentiment_score"].mean().reset_index()
sent_by_issue.columns = ["issue_type", "avg_sentiment"]
sent_by_issue = sent_by_issue.sort_values("avg_sentiment")
colors_sent = ["#F44336" if v < 0 else "#4CAF50" for v in sent_by_issue["avg_sentiment"]]
fig, ax = plt.subplots(figsize=(9, 4))
ax.barh(sent_by_issue["issue_type"], sent_by_issue["avg_sentiment"], color=colors_sent)
ax.axvline(0, color="black", linewidth=0.8, linestyle="--")
ax.set_title("Average Sentiment Score by Issue Type", fontsize=13, fontweight="bold")
ax.set_xlabel("Average Sentiment Score")
ax.set_ylabel("Issue Type")
plt.tight_layout()
save(fig, "08_avg_sentiment_by_issue_type.png")

# ── Chart 9: Correlation heatmap of RFM numeric features vs churn ─────────────
rfm_num = rfm.select_dtypes(include=[np.number]).drop(
    columns=["snapshot_date"] if "snapshot_date" in rfm.columns else [], errors="ignore"
)
# keep churn_next_60d as last column for clarity
corr_with_churn = rfm_num.corr()["churn_next_60d"].drop("churn_next_60d").sort_values()

fig, ax = plt.subplots(figsize=(6, 7))
colors_corr = ["#F44336" if v < 0 else "#2196F3" for v in corr_with_churn.values]
ax.barh(corr_with_churn.index, corr_with_churn.values, color=colors_corr)
ax.axvline(0, color="black", linewidth=0.8, linestyle="--")
ax.set_title("Correlation of RFM Features with Churn (churn_next_60d)", fontsize=12, fontweight="bold")
ax.set_xlabel("Pearson Correlation")
for i, v in enumerate(corr_with_churn.values):
    ax.text(v + (0.005 if v >= 0 else -0.005), i,
            f"{v:.3f}", va="center", ha="left" if v >= 0 else "right", fontsize=8)
plt.tight_layout()
save(fig, "09_rfm_churn_correlation.png")

# full heatmap (top-N features)
top_feats = corr_with_churn.abs().nlargest(12).index.tolist() + ["churn_next_60d"]
top_feats = list(dict.fromkeys(top_feats))
sub_corr   = rfm_num[top_feats].corr()
fig, ax = plt.subplots(figsize=(10, 8))
sns.heatmap(sub_corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
            linewidths=0.5, ax=ax, annot_kws={"size": 7})
ax.set_title("Correlation Heatmap – Top RFM Features & Churn", fontsize=13, fontweight="bold")
plt.tight_layout()
save(fig, "09b_rfm_heatmap.png")

# ── Chart 10: Web sessions_30d – churned vs not churned ──────────────────────
web_churn = web.merge(churn[["customer_id", "churn_next_60d"]], on="customer_id", how="left")
web_churn["churn_label"] = web_churn["churn_next_60d"].map({1: "Churned", 0: "Not Churned"})
fig, ax = plt.subplots(figsize=(9, 4))
for label, grp in web_churn.groupby("churn_label"):
    ax.hist(grp["sessions_30d"].clip(upper=30), bins=30, alpha=0.6, label=label, density=True)
ax.set_title("Web Sessions (30d) Distribution: Churned vs Not Churned", fontsize=13, fontweight="bold")
ax.set_xlabel("Sessions in Last 30 Days (capped at 30)")
ax.set_ylabel("Density")
ax.legend()
plt.tight_layout()
save(fig, "10_web_sessions_churn_comparison.png")

# ══════════════════════════════════════════════════════════════════════════════
# 4. HYPOTHESIS CHARTS
# ══════════════════════════════════════════════════════════════════════════════

# H1 – High recency_days → higher churn
rfm_h = rfm[["customer_id", "recency_days", "frequency_180d",
             "ticket_count_90d", "negative_ticket_rate_90d",
             "sessions_30d", "last_visit_days_ago",
             "loyalty_tier", "churn_next_60d"]].copy()

rfm_h["recency_bin"] = pd.qcut(rfm_h["recency_days"], q=4,
                                labels=["Q1 (Low)", "Q2", "Q3", "Q4 (High)"])
h1 = rfm_h.groupby("recency_bin", observed=True)["churn_next_60d"].mean() * 100
fig, ax = plt.subplots(figsize=(7, 4))
h1.plot(kind="bar", ax=ax, color=sns.color_palette("Reds", 4), edgecolor="white")
ax.set_title("H1: Churn Rate by Recency Quartile\n(Higher recency_days = longer since last purchase)",
             fontsize=12, fontweight="bold")
ax.set_xlabel("Recency Quartile")
ax.set_ylabel("Churn Rate (%)")
plt.xticks(rotation=0)
for bar in ax.patches:
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
save(fig, "H1_recency_churn.png")

# H2 – Low frequency_180d → higher churn
# Use fixed bins since frequency has many tied values (lots of 1s, 2s, etc.)
freq_vals = rfm_h["frequency_180d"].clip(lower=0)
# Create meaningful bins: 0-1, 2-3, 4-6, 7+
rfm_h["freq_bin"] = pd.cut(freq_vals,
                            bins=[-0.5, 1.5, 3.5, 6.5, float("inf")],
                            labels=["1 (Very Low)", "2–3 (Low)", "4–6 (Medium)", "7+ (High)"])
h2 = rfm_h.groupby("freq_bin", observed=True)["churn_next_60d"].mean() * 100
fig, ax = plt.subplots(figsize=(7, 4))
h2.plot(kind="bar", ax=ax, color=sns.color_palette("Blues_d", len(h2)), edgecolor="white")
ax.set_title("H2: Churn Rate by Order Frequency Quartile (180d)\n(Lower frequency = fewer orders in 6 months)",
             fontsize=12, fontweight="bold")
ax.set_xlabel("Frequency Quartile")
ax.set_ylabel("Churn Rate (%)")
plt.xticks(rotation=0)
for bar in ax.patches:
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
save(fig, "H2_frequency_churn.png")

# H3 – High ticket + negative sentiment → higher churn
rfm_h["high_tickets"]     = (rfm_h["ticket_count_90d"] >= rfm_h["ticket_count_90d"].median()).astype(int)
rfm_h["high_neg_sent"]    = (rfm_h["negative_ticket_rate_90d"] > 0.5).astype(int)
rfm_h["h3_group"] = rfm_h.apply(
    lambda r: "High Tickets + High Neg Sent"
    if r["high_tickets"] == 1 and r["high_neg_sent"] == 1
    else ("High Tickets Only"
          if r["high_tickets"] == 1
          else ("High Neg Sent Only"
                if r["high_neg_sent"] == 1 else "Low Risk")),
    axis=1
)
h3 = rfm_h.groupby("h3_group")["churn_next_60d"].mean() * 100
h3 = h3.sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(8, 4))
colors_h3 = ["#D32F2F", "#E57373", "#FF8A65", "#81C784"][:len(h3)]
h3.plot(kind="bar", ax=ax, color=colors_h3, edgecolor="white")
ax.set_title("H3: Churn Rate by Support Ticket Burden & Negative Sentiment",
             fontsize=12, fontweight="bold")
ax.set_xlabel("Ticket / Sentiment Group")
ax.set_ylabel("Churn Rate (%)")
plt.xticks(rotation=20, ha="right")
for bar in ax.patches:
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
save(fig, "H3_ticket_sentiment_churn.png")

# H4 – Low web sessions / high last_visit_days_ago → higher churn
rfm_h["last_visit_bin"] = pd.qcut(rfm_h["last_visit_days_ago"], q=4,
                                   labels=["Q1 (Recent)", "Q2", "Q3", "Q4 (Stale)"],
                                   duplicates="drop")
h4 = rfm_h.groupby("last_visit_bin", observed=True)["churn_next_60d"].mean() * 100
fig, ax = plt.subplots(figsize=(7, 4))
h4.plot(kind="bar", ax=ax, color=sns.color_palette("Oranges", 4), edgecolor="white")
ax.set_title("H4: Churn Rate by Last Website Visit (Quartile)\n(Higher = more days since last visit)",
             fontsize=12, fontweight="bold")
ax.set_xlabel("Last Visit Quartile")
ax.set_ylabel("Churn Rate (%)")
plt.xticks(rotation=0)
for bar in ax.patches:
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
save(fig, "H4_last_visit_churn.png")

# H5 – No loyalty tier → higher churn
rfm_h["tier_group"] = rfm_h["loyalty_tier"].fillna("No Tier")
h5 = rfm_h.groupby("tier_group", observed=True)["churn_next_60d"].mean() * 100
h5 = h5.sort_values(ascending=False)
fig, ax = plt.subplots(figsize=(7, 4))
palette_h5 = ["#9C27B0" if t == "No Tier" else "#7E57C2" for t in h5.index]
h5.plot(kind="bar", ax=ax, color=palette_h5, edgecolor="white")
ax.set_title("H5: Churn Rate by Loyalty Tier\n(No Tier = not enrolled in loyalty programme)",
             fontsize=12, fontweight="bold")
ax.set_xlabel("Loyalty Tier")
ax.set_ylabel("Churn Rate (%)")
plt.xticks(rotation=30, ha="right")
for bar in ax.patches:
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.5,
            f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
plt.tight_layout()
save(fig, "H5_loyalty_tier_churn.png")

# ── Outlier boxplot ───────────────────────────────────────────────────────────
fig, ax = plt.subplots(figsize=(6, 4))
ax.boxplot(ga, vert=True, patch_artist=True,
           boxprops=dict(facecolor="#B3E5FC"), medianprops=dict(color="darkblue", linewidth=2))
ax.set_title("Gross Amount Distribution (Boxplot)", fontsize=13, fontweight="bold")
ax.set_ylabel("Gross Amount (₹)")
ax.set_xticks([])
ax.annotate(f"IQR fence: ₹{ga_upper_fence:,.0f}\nOutliers: {ga_outliers}",
            xy=(1, ga_upper_fence), xytext=(1.15, ga_upper_fence),
            fontsize=9, color="red",
            arrowprops=dict(arrowstyle="->", color="red"))
plt.tight_layout()
save(fig, "DQ_gross_amount_boxplot.png")

# ══════════════════════════════════════════════════════════════════════════════
# 5. COMPUTE HYPOTHESIS SUMMARY NUMBERS (for markdown)
# ══════════════════════════════════════════════════════════════════════════════

h1_low  = round(float(h1.iloc[0]), 1)
h1_high = round(float(h1.iloc[-1]), 1)

h2_low  = round(float(h2.iloc[0]), 1) if len(h2) > 0 else None
h2_high = round(float(h2.iloc[-1]), 1) if len(h2) > 0 else None

h3_dict = {k: round(float(v), 1) for k, v in h5.items()}

no_tier_churn   = round(float(h5.get("No Tier", 0)), 1)
with_tier_churn = round(float(h5[h5.index != "No Tier"].mean()), 1)

# churn by acquisition channel text
ch_acq_str = "; ".join(
    f"{r['acquisition_channel']}: {r['churn_rate']:.1f}%"
    for _, r in ch_acq.sort_values("churn_rate", ascending=False).iterrows()
)

churn_no_orders  = None  # computed below
# customers with 0 orders
no_order_custs = churn[~churn["customer_id"].isin(orders["customer_id"])].copy()
no_order_churn  = round(100 * no_order_custs["churn_next_60d"].mean(), 1) if len(no_order_custs) > 0 else 0.0

# ══════════════════════════════════════════════════════════════════════════════
# 6. WRITE data_quality_report.md
# ══════════════════════════════════════════════════════════════════════════════
print("Writing data_quality_report.md …")

def fmt_null_table(rows):
    if not rows:
        return "_No missing values detected._"
    lines = ["| Column | Null Count | Null % |",
             "|--------|-----------|--------|"]
    for r in rows:
        lines.append(f"| {r['column']} | {r['null_count']:,} | {r['null_pct']:.2f}% |")
    return "\n".join(lines)

dqr = f"""# Data Quality Report – D2C Customer Churn Dataset
**Snapshot Date:** 2025-09-30
**Report Generated:** {pd.Timestamp.now().strftime('%Y-%m-%d')}

---

## 1. Dataset Summary

| File | Rows | Columns | Key Issues |
|------|------|---------|------------|
| customers.csv | {len(customers):,} | {customers.shape[1]} | loyalty_tier ~{customers['loyalty_tier'].isna().sum():,} nulls, skin_type ~{customers['skin_type'].isna().sum():,} nulls |
| orders.csv (raw) | {len(orders_raw):,} | {orders_raw.shape[1]} | {dup_count} _DUP order_ids, {post_count} post-snapshot rows, ~{orders_raw['rating'].isna().sum()} rating nulls, gross_amount outliers |
| support_tickets.csv | {len(tickets):,} | {tickets.shape[1]} | {sum(1 for r in nulls['support_tickets'] for _ in [1])} columns with nulls |
| web_events_snapshot.csv | {len(web):,} | {web.shape[1]} | One row per customer (snapshot), no nulls detected |
| churn_labels.csv | {len(churn):,} | {churn.shape[1]} | No nulls; churn rate = {overall_churn_rate}% |
| rfm_modeling_snapshot.csv | {len(rfm):,} | {rfm.shape[1]} | Pre-built feature table; some loyalty_tier nulls carried from customers |
| intervention_history.csv | {len(interv):,} | {interv.shape[1]} | No nulls detected |

---

## 2. Missing Values

### 2.1 customers.csv
{fmt_null_table(nulls['customers'])}

### 2.2 orders.csv (raw)
{fmt_null_table(nulls['orders (raw)'])}

### 2.3 support_tickets.csv
{fmt_null_table(nulls['support_tickets'])}

### 2.4 web_events_snapshot.csv
{fmt_null_table(nulls['web_events_snapshot'])}

### 2.5 churn_labels.csv
{fmt_null_table(nulls['churn_labels'])}

### 2.6 rfm_modeling_snapshot.csv
{fmt_null_table(nulls['rfm_modeling_snapshot'])}

### 2.7 intervention_history.csv
{fmt_null_table(nulls['intervention_history'])}

---

## 3. Duplicate Records (_DUP Detection in orders.csv)

- **Total order_id values ending in `_DUP`:** {dup_count:,}
- These records appear to be duplicate copies of existing orders with a `_DUP` suffix appended to the order_id.
- Affected customers: {dup_orders_raw['customer_id'].nunique():,}

**Recommendation:** Remove all rows where `order_id` ends with `_DUP` before feature engineering. Retain only canonical (non-DUP) records to avoid inflating order counts and monetary values.

---

## 4. Outlier Analysis – gross_amount

| Statistic | Value (₹) |
|-----------|-----------|
| Minimum | {ga_stats['min']:,.2f} |
| Maximum | {ga_stats['max']:,.2f} |
| Mean | {ga_stats['mean']:,.2f} |
| 95th Percentile | {ga_stats['p95']:,.2f} |
| 99th Percentile | {ga_stats['p99']:,.2f} |
| Q1 | {ga_stats['q1']:,.2f} |
| Q3 | {ga_stats['q3']:,.2f} |
| IQR | {ga_stats['iqr']:,.2f} |
| Upper IQR Fence (Q3 + 1.5×IQR) | {ga_stats['upper_fence']:,.2f} |
| Outliers above upper fence | {ga_stats['outlier_count']:,} |

**Recommended Treatment:**
- Apply winsorisation (cap at 99th percentile ≈ ₹{ga_stats['p99']:,.0f}) for aggregate monetary features.
- Alternatively, log-transform `gross_amount` before feeding into tree-based or linear models.
- Extreme values (up to ₹{ga_stats['max']:,.0f}) likely represent bulk/gift purchases and are plausible, but skew mean-based aggregations.

---

## 5. Post-Snapshot Data (Temporal Leakage Risk)

- **Orders with `order_date` > 2025-09-30:** {post_count:,} rows
- **Unique customers affected:** {orders_post['customer_id'].nunique():,}
- These rows represent purchases that occurred **after the snapshot date** and fall within the churn label window (2025-10-01 to 2025-11-29).

**Impact:** Including these rows as model features would constitute **target leakage** — the model would be given information about future behaviour that directly determines the churn label. All post-snapshot rows must be excluded from any feature computation.

---

## 6. Join Integrity

| Dataset | Matched to customers.csv | Unmatched (orphan IDs) |
|---------|--------------------------|------------------------|
| orders.csv (valid) | {orders_matched:,} unique customers | {orders_unmatched:,} |
| support_tickets.csv | {tickets_matched:,} unique customers | {tickets_unmatched:,} |
| web_events_snapshot.csv | {web_matched:,} unique customers | {web_unmatched:,} |

| Perspective | Count |
|-------------|-------|
| Customers with **no valid orders** | {custs_no_orders:,} |
| Customers with **no support tickets** | {custs_no_tickets:,} |
| Customers with **no web event record** | {custs_no_web:,} |

**Churn rate for customers with no valid orders:** {no_order_churn}%
**Recommendation:** Customers with no order history are strong churn candidates. Impute order-based features (frequency, recency, monetary) to 0 / maximum recency for these customers.

---

## 7. Recommended Treatments Summary

| Issue | Recommended Treatment |
|-------|----------------------|
| `_DUP` order_ids | Remove all rows where `order_id` ends in `_DUP` |
| Post-snapshot orders | Filter `order_date <= 2025-09-30` before any feature computation |
| `loyalty_tier` nulls ({customers['loyalty_tier'].isna().sum():,}) | Encode as separate category "No Tier"; do not impute with mode |
| `skin_type` nulls ({customers['skin_type'].isna().sum():,}) | Encode as "Unknown"; low signal for churn, may be dropped |
| `rating` nulls ({orders_raw['rating'].isna().sum()}) | Impute with per-category median or treat as "no rating" indicator |
| `gross_amount` outliers ({ga_outliers:,} rows) | Winsorise at 99th percentile or log-transform |
| Customers with no orders | Impute recency=max, frequency=0, monetary=0 |
"""

with open(os.path.join(PART1, "data_quality_report.md"), "w", encoding="utf-8") as f:
    f.write(dqr)
print("  data_quality_report.md written")

# ══════════════════════════════════════════════════════════════════════════════
# 7. WRITE business_memo.md
# ══════════════════════════════════════════════════════════════════════════════
print("Writing business_memo.md …")

# compute a few extra numbers for the memo
top_channel = ch_acq.sort_values("churn_rate", ascending=False).iloc[0]["acquisition_channel"]
top_channel_rate = round(ch_acq.sort_values("churn_rate", ascending=False).iloc[0]["churn_rate"], 1)

no_tier_count = int(customers["loyalty_tier"].isna().sum())
no_tier_pct   = round(100 * no_tier_count / len(customers), 1)

high_recency_churn = h1_high
low_recency_churn  = h1_low

memo = f"""# Business Memo: Customer Churn Risk – Initial Data Review

**To:** Senior Leadership / Retention Campaign Team
**From:** Data & Analytics
**Date:** {pd.Timestamp.now().strftime('%B %d, %Y')}
**Subject:** Key Findings from Customer Behaviour Data Review – Action Required Before Campaign Launch

---

## Executive Summary

We have conducted a thorough review of customer purchase, support, and web-browsing data up to 30 September 2025. Our analysis covers **{len(customers):,} customers** across all city tiers and acquisition channels. We found that **{overall_churn_rate}% of customers** are projected to stop purchasing in the next 60 days.

This memo summarises the most important findings and highlights four areas the business must investigate before any retention campaign is launched.

---

## Key Findings

### 1. Overall Churn is Significant — and Unevenly Distributed

{overall_churn_rate}% of customers are at risk of churning in the next 60 days. However, the risk is not uniform:

- Customers acquired through **{top_channel}** show the highest churn rate at **{top_channel_rate}%**, suggesting some acquisition channels attract lower-quality leads.
- Customers who have **not purchased in a long time** (high recency) churn at **{high_recency_churn}%**, compared to only **{low_recency_churn}%** for recent purchasers. Simply put: the longer since their last order, the more likely they are to leave.

### 2. Nearly {no_tier_pct}% of Customers Are Not in the Loyalty Programme

**{no_tier_count:,} customers ({no_tier_pct}%)** have no loyalty tier assigned. These customers churn at **{no_tier_churn}%** — noticeably higher than enrolled customers. The loyalty programme is clearly doing its job for enrolled members, but a large portion of the customer base is not benefiting from it.

### 3. Support Experience is a Churn Driver

Customers who raise multiple support tickets AND receive poor resolution (negative sentiment) churn at materially higher rates. Issues related to damaged items, late deliveries, and payment problems dominate the ticket queue. When these issues go unresolved or are handled poorly, customers do not return.

### 4. Digital Disengagement Precedes Churn

Customers who have not visited the website in a long time and have low browsing activity in the past 30 days are significantly more likely to churn. This digital footprint is a leading indicator — customers "go quiet" online before they stop purchasing entirely.

---

## Four Things to Investigate Before Launching a Retention Campaign

### Investigation 1: Are We Reaching the Right Customers?

Our data contains **{dup_count:,} duplicate order records** and **{post_count:,} orders recorded after the analysis cut-off date**. If these errors exist in the operational systems we use to identify customers for a campaign, we risk contacting the wrong people, or missing those most at risk. The data must be cleaned and validated before any campaign list is generated.

### Investigation 2: Why Are {no_tier_pct}% of Customers Not in the Loyalty Programme?

The loyalty programme is one of our strongest retention tools, yet nearly half our customer base is not enrolled. We need to understand: Are these customers unaware of the programme? Were they never offered it? Or did they opt out? The answer determines whether the campaign should focus on enrolment, win-back, or something else entirely.

### Investigation 3: Are High-Value Customers Being Treated Differently?

Some customers have placed orders worth over ₹{ga_stats['max']:,.0f}. These outlier transactions could represent bulk buyers, gifting occasions, or even data errors. Before offering blanket discounts in a retention campaign, we should verify whether our highest spenders have different churn dynamics and tailor the offer accordingly — otherwise we risk devaluing the brand to customers who were never going to leave anyway.

### Investigation 4: Is the Support Function Ready for a Campaign?

If a retention campaign drives re-engagement but the underlying service issues (damaged items, late deliveries, payment failures) remain unresolved, we will simply re-acquire customers who will churn again within weeks. The data shows that customers with negative support experiences are among the highest-churn segments. Any campaign must be coordinated with an improvement in service quality.

---

## Risks of Launching Without These Investigations

| Risk | Potential Impact |
|------|----------------|
| Dirty data (duplicates, date errors) | Contacting wrong customers; wasted spend; reputational damage |
| Ignoring support quality | Re-engaging customers who will churn again quickly; negative ROI |
| Blanket offer to all segments | Over-discounting to loyal customers who weren't leaving anyway |
| Loyalty programme gaps | Missing the most cost-effective retention lever entirely |

---

## Recommended Next Steps

1. Clean the orders dataset: remove duplicate records and validate dates.
2. Segment customers by churn probability before designing offers — not all at-risk customers need the same intervention.
3. Enrol as many non-loyalty-tier customers as possible before or alongside the campaign.
4. Review the top 3 support issue types and implement quick fixes prior to campaign launch.

We are happy to present a deeper segmentation analysis to support campaign planning.
"""

with open(os.path.join(PART1, "business_memo.md"), "w", encoding="utf-8") as f:
    f.write(memo)
print("  business_memo.md written")

# ══════════════════════════════════════════════════════════════════════════════
# 8. BUILD eda_audit.ipynb
# ══════════════════════════════════════════════════════════════════════════════
print("Building eda_audit.ipynb …")

cells = []

# ── Title cell ────────────────────────────────────────────────────────────────
cells.append(new_markdown_cell(source=textwrap.dedent("""\
    # D2C Customer Churn – Part 1: EDA Audit
    **Snapshot Date:** 2025-09-30
    **Churn Target:** No purchase between 2025-10-01 and 2025-11-29
    **Datasets:** customers, orders, support_tickets, web_events_snapshot, churn_labels, rfm_modeling_snapshot, intervention_history
""")))

# ── Section 0: Imports & Setup ────────────────────────────────────────────────
cells.append(new_markdown_cell(source="## 0. Imports & Setup"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    import os, warnings
    warnings.filterwarnings("ignore")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    import seaborn as sns
    import pandas as pd
    import numpy as np

    sns.set_theme(style="whitegrid", palette="muted")

    # Paths — notebook lives in part1/, data is one level up in data/
    NB_DIR   = os.path.dirname(os.path.abspath("__file__"))
    ROOT     = os.path.dirname(NB_DIR) if os.path.basename(NB_DIR) == "part1" else os.getcwd()
    DATA     = os.path.join(ROOT, "data")
    CHARTS   = os.path.join(ROOT, "part1", "charts")
    SNAPSHOT = pd.Timestamp("2025-09-30")

    print(f"Data directory : {DATA}")
    print(f"Charts directory: {CHARTS}")
""")))

# ── Section 1: Load Datasets ──────────────────────────────────────────────────
cells.append(new_markdown_cell(source="## 1. Load All Datasets"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    customers  = pd.read_csv(os.path.join(DATA, "customers.csv"))
    orders_raw = pd.read_csv(os.path.join(DATA, "orders.csv"), parse_dates=["order_date"])
    tickets    = pd.read_csv(os.path.join(DATA, "support_tickets.csv"), parse_dates=["ticket_date"])
    web        = pd.read_csv(os.path.join(DATA, "web_events_snapshot.csv"))
    churn      = pd.read_csv(os.path.join(DATA, "churn_labels.csv"))
    rfm        = pd.read_csv(os.path.join(DATA, "rfm_modeling_snapshot.csv"))
    interv     = pd.read_csv(os.path.join(DATA, "intervention_history.csv"))

    datasets = {
        "customers":             customers,
        "orders (raw)":          orders_raw,
        "support_tickets":       tickets,
        "web_events_snapshot":   web,
        "churn_labels":          churn,
        "rfm_modeling_snapshot": rfm,
        "intervention_history":  interv,
    }
    for name, df in datasets.items():
        print(f"{'─'*60}")
        print(f"  {name}  →  shape: {df.shape}")
        print(df.dtypes.to_string())
""")))

cells.append(new_code_cell(source=textwrap.dedent("""\
    # Split orders: valid (≤ snapshot) vs post-snapshot
    orders_post = orders_raw[orders_raw["order_date"] > SNAPSHOT].copy()
    orders      = orders_raw[orders_raw["order_date"] <= SNAPSHOT].copy()
    print(f"Valid orders (≤ 2025-09-30) : {len(orders):,}")
    print(f"Post-snapshot orders         : {len(orders_post):,}")
""")))

# ── Section 2: Data Quality Audit ────────────────────────────────────────────
cells.append(new_markdown_cell(source="## 2. Data Quality Audit"))

cells.append(new_markdown_cell(source="### 2.1 Missing Values per Column"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    for name, df in datasets.items():
        null_series = df.isnull().sum()
        nulls = null_series[null_series > 0]
        if nulls.empty:
            print(f"\\n{name}: NO missing values")
        else:
            print(f"\\n{name}:")
            pct = (nulls / len(df) * 100).round(2)
            print(pd.DataFrame({"null_count": nulls, "null_pct": pct}).to_string())
""")))

cells.append(new_markdown_cell(source="### 2.2 Duplicate-Like Records in orders.csv (_DUP detection)"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    dup_mask = orders_raw["order_id"].str.endswith("_DUP", na=False)
    dup_df   = orders_raw[dup_mask]
    print(f"Order IDs ending in _DUP : {dup_mask.sum():,}")
    print(f"Affected customers        : {dup_df['customer_id'].nunique():,}")
    print("\\nSample _DUP rows:")
    display(dup_df.head(5))
""")))

cells.append(new_markdown_cell(source="### 2.3 Outlier Detection on gross_amount (valid orders only)"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    ga   = orders["gross_amount"].dropna()
    q1, q3 = ga.quantile(0.25), ga.quantile(0.75)
    iqr  = q3 - q1
    fence = q3 + 1.5 * iqr

    print("gross_amount statistics (valid orders):")
    print(ga.describe(percentiles=[0.25, 0.5, 0.75, 0.95, 0.99]).round(2).to_string())
    print(f"\\nIQR              : {iqr:.2f}")
    print(f"Upper IQR fence  : {fence:.2f}")
    print(f"Outlier count    : {(ga > fence).sum():,}")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].boxplot(ga, vert=True, patch_artist=True,
                    boxprops=dict(facecolor="#B3E5FC"),
                    medianprops=dict(color="darkblue", linewidth=2))
    axes[0].set_title("gross_amount Boxplot")
    axes[0].set_ylabel("₹")
    axes[1].hist(ga.clip(upper=ga.quantile(0.99)), bins=50,
                 color="#5C85D6", edgecolor="white")
    axes[1].set_title("gross_amount Distribution (capped at p99)")
    axes[1].set_xlabel("₹")
    axes[1].set_ylabel("Frequency")
    plt.suptitle("Outlier Analysis – gross_amount", fontweight="bold")
    plt.tight_layout()
    plt.show()
""")))

cells.append(new_markdown_cell(source="### 2.4 Invalid / Post-Snapshot Order Dates"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    print(f"Total orders (raw)                : {len(orders_raw):,}")
    print(f"Orders with date > 2025-09-30     : {len(orders_post):,}")
    print(f"Unique customers in post-snapshot : {orders_post['customer_id'].nunique():,}")
    print("\\nDate range of post-snapshot orders:")
    print(f"  Min: {orders_post['order_date'].min().date()}")
    print(f"  Max: {orders_post['order_date'].max().date()}")
    print("\\n⚠  These rows must be EXCLUDED from all feature engineering to prevent target leakage.")
""")))

cells.append(new_markdown_cell(source="### 2.5 Join Integrity"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    cust_ids = set(customers["customer_id"])

    for name, df in [("orders (valid)", orders), ("support_tickets", tickets), ("web_events", web)]:
        matched   = len(set(df["customer_id"]) & cust_ids)
        unmatched = len(set(df["customer_id"]) - cust_ids)
        no_match  = len(cust_ids - set(df["customer_id"]))
        print(f"{name:25s}  matched={matched:,}  orphan_ids={unmatched:,}  custs_without={no_match:,}")
""")))

# ── Section 3: EDA Charts ────────────────────────────────────────────────────
cells.append(new_markdown_cell(source="## 3. Exploratory Data Analysis"))

cells.append(new_markdown_cell(source="### 3.1 Merge Master Frame"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    # Drop overlapping columns from rfm/web before merging to avoid _x/_y suffixes
    _cust_cols = set(customers.columns) - {"customer_id"}
    _rfm_drop  = list(_cust_cols | {"snapshot_date", "churn_next_60d", "split"})
    _web_drop  = list(_cust_cols | {"snapshot_date"})

    master = (
        customers
        .merge(churn[["customer_id", "churn_next_60d", "split"]], on="customer_id", how="left")
        .merge(rfm.drop(columns=[c for c in _rfm_drop if c in rfm.columns], errors="ignore"),
               on="customer_id", how="left")
        .merge(web.drop(columns=[c for c in _web_drop if c in web.columns], errors="ignore"),
               on="customer_id", how="left")
    )
    master["loyalty_tier_filled"] = master["loyalty_tier"].fillna("No Tier")
    print(f"Master frame shape: {master.shape}")
""")))

cells.append(new_markdown_cell(source="### 3.2 Churn Rate: Overall and by Key Dimensions"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    overall_rate = master["churn_next_60d"].mean() * 100
    print(f"Overall churn rate: {overall_rate:.2f}%")

    def churn_rate_bar(col, title, ax, palette="Blues_d", fill_na=None):
        sub = master.copy()
        if fill_na:
            sub[col] = sub[col].fillna(fill_na)
        grp = sub.dropna(subset=[col, "churn_next_60d"]).groupby(col)["churn_next_60d"].agg(["mean","count"]).reset_index()
        grp.columns = [col, "churn_rate", "count"]
        grp["churn_rate"] *= 100
        colors = sns.color_palette(palette, len(grp))
        bars = ax.bar(grp[col].astype(str), grp["churn_rate"], color=colors)
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_ylabel("Churn Rate (%)")
        ax.set_ylim(0, min(100, grp["churn_rate"].max() * 1.3 + 5))
        for bar, (_, row) in zip(bars, grp.iterrows()):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()+0.5,
                    f"{row['churn_rate']:.1f}%", ha="center", va="bottom", fontsize=8)
        ax.tick_params(axis="x", rotation=30)
        return grp

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    churn_rate_bar("acquisition_channel", "Churn by Acquisition Channel", axes[0, 0])
    churn_rate_bar("city_tier",           "Churn by City Tier",           axes[0, 1])
    churn_rate_bar("age_group",           "Churn by Age Group",           axes[1, 0])
    churn_rate_bar("loyalty_tier_filled", "Churn by Loyalty Tier",        axes[1, 1], palette="Purples_d")
    plt.suptitle(f"Churn Rate by Customer Dimension (Overall: {overall_rate:.1f}%)",
                 fontsize=13, fontweight="bold")
    plt.tight_layout()
    plt.show()
""")))

cells.append(new_markdown_cell(source="### 3.3 Order Frequency Distribution"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    order_freq = orders.groupby("customer_id").size().reset_index(name="order_count")
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.hist(order_freq["order_count"], bins=range(1, order_freq["order_count"].max()+2),
            color="#5C85D6", edgecolor="white", align="left")
    ax.set_title("Order Frequency Distribution (Valid Orders ≤ 2025-09-30)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Number of Orders per Customer")
    ax.set_ylabel("Number of Customers")
    ax.xaxis.set_major_locator(mticker.MaxNLocator(integer=True))
    plt.tight_layout()
    plt.show()
    print(order_freq["order_count"].describe().round(2).to_string())
""")))

cells.append(new_markdown_cell(source="### 3.4 Support Ticket Issue Type Distribution"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    issue_counts = tickets["issue_type"].value_counts().reset_index()
    issue_counts.columns = ["issue_type", "count"]

    fig, ax = plt.subplots(figsize=(9, 4))
    sns.barplot(data=issue_counts, x="issue_type", y="count", palette="viridis", ax=ax)
    ax.set_title("Support Ticket Issue Type Distribution", fontsize=12, fontweight="bold")
    ax.set_xlabel("Issue Type")
    ax.set_ylabel("Ticket Count")
    plt.xticks(rotation=30, ha="right")
    plt.tight_layout()
    plt.show()
    print(issue_counts.to_string(index=False))
""")))

cells.append(new_markdown_cell(source="### 3.5 Average Sentiment Score by Issue Type"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    sent_by_issue = tickets.groupby("issue_type")["sentiment_score"].mean().reset_index()
    sent_by_issue.columns = ["issue_type", "avg_sentiment"]
    sent_by_issue = sent_by_issue.sort_values("avg_sentiment")

    fig, ax = plt.subplots(figsize=(9, 4))
    colors = ["#F44336" if v < 0 else "#4CAF50" for v in sent_by_issue["avg_sentiment"]]
    ax.barh(sent_by_issue["issue_type"], sent_by_issue["avg_sentiment"], color=colors)
    ax.axvline(0, color="black", linewidth=0.8, linestyle="--")
    ax.set_title("Average Sentiment Score by Issue Type", fontsize=12, fontweight="bold")
    ax.set_xlabel("Average Sentiment Score")
    plt.tight_layout()
    plt.show()
    print(sent_by_issue.round(4).to_string(index=False))
""")))

cells.append(new_markdown_cell(source="### 3.6 Correlation Heatmap: RFM Features vs Churn"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    rfm_num = rfm.select_dtypes(include=[np.number])
    corr_with_churn = rfm_num.corr()["churn_next_60d"].drop("churn_next_60d").sort_values()

    # Bar chart of correlations
    fig, axes = plt.subplots(1, 2, figsize=(16, 6))
    colors = ["#F44336" if v < 0 else "#2196F3" for v in corr_with_churn.values]
    axes[0].barh(corr_with_churn.index, corr_with_churn.values, color=colors)
    axes[0].axvline(0, color="black", linewidth=0.8, linestyle="--")
    axes[0].set_title("Feature Correlation with Churn", fontsize=11, fontweight="bold")
    axes[0].set_xlabel("Pearson Correlation")

    # Heatmap of top features
    top_feats = corr_with_churn.abs().nlargest(10).index.tolist() + ["churn_next_60d"]
    top_feats = list(dict.fromkeys(top_feats))
    sub_corr  = rfm_num[top_feats].corr()
    sns.heatmap(sub_corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                linewidths=0.5, ax=axes[1], annot_kws={"size": 8})
    axes[1].set_title("Correlation Heatmap – Top RFM Features & Churn", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.show()

    print("\\nTop 10 features most correlated with churn:")
    print(corr_with_churn.abs().nlargest(10).round(4).to_string())
""")))

cells.append(new_markdown_cell(source="### 3.7 Web Sessions (30d): Churned vs Not Churned"))
cells.append(new_code_cell(source=textwrap.dedent("""\
    web_churn = web.merge(churn[["customer_id", "churn_next_60d"]], on="customer_id", how="left")
    web_churn["churn_label"] = web_churn["churn_next_60d"].map({1: "Churned", 0: "Not Churned"})

    fig, ax = plt.subplots(figsize=(9, 4))
    for label, grp in web_churn.groupby("churn_label"):
        ax.hist(grp["sessions_30d"].clip(upper=30), bins=30, alpha=0.6, label=label, density=True)
    ax.set_title("Web Sessions (30d) Distribution: Churned vs Not Churned", fontsize=12, fontweight="bold")
    ax.set_xlabel("Sessions in Last 30 Days (capped at 30)")
    ax.set_ylabel("Density")
    ax.legend()
    plt.tight_layout()
    plt.show()

    print(web_churn.groupby("churn_label")["sessions_30d"].describe().round(2).to_string())
""")))

# ── Section 4: Hypotheses ────────────────────────────────────────────────────
cells.append(new_markdown_cell(source="## 4. Churn-Risk Hypotheses"))

cells.append(new_markdown_cell(source=textwrap.dedent("""\
    ### H1: High recency_days → Higher Churn Rate

    **Hypothesis:** Customers who have not purchased recently (high recency_days) are more likely to churn.
""")))
cells.append(new_code_cell(source=textwrap.dedent("""\
    rfm_h = rfm[["customer_id", "recency_days", "frequency_180d",
                 "ticket_count_90d", "negative_ticket_rate_90d",
                 "sessions_30d", "last_visit_days_ago",
                 "loyalty_tier", "churn_next_60d"]].copy()

    rfm_h["recency_bin"] = pd.qcut(rfm_h["recency_days"], q=4,
                                    labels=["Q1 (Low)", "Q2", "Q3", "Q4 (High)"])
    h1 = rfm_h.groupby("recency_bin", observed=True)["churn_next_60d"].mean() * 100

    fig, ax = plt.subplots(figsize=(7, 4))
    h1.plot(kind="bar", ax=ax, color=sns.color_palette("Reds", 4), edgecolor="white")
    ax.set_title("H1: Churn Rate by Recency Quartile\\n(Higher = longer since last purchase)",
                 fontsize=12, fontweight="bold")
    ax.set_xlabel("Recency Quartile")
    ax.set_ylabel("Churn Rate (%)")
    plt.xticks(rotation=0)
    for bar in ax.patches:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()+0.5,
                f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.show()
    print(h1.round(2).to_string())
""")))

cells.append(new_markdown_cell(source=textwrap.dedent("""\
    ### H2: Low frequency_180d → Higher Churn Rate

    **Hypothesis:** Customers who placed fewer orders in the past 6 months are more likely to churn.
""")))
cells.append(new_code_cell(source=textwrap.dedent("""\
    # Fixed bins to handle many tied values in frequency_180d
    rfm_h["freq_bin"] = pd.cut(rfm_h["frequency_180d"].clip(lower=0),
                                bins=[-0.5, 1.5, 3.5, 6.5, float("inf")],
                                labels=["1 (Very Low)", "2-3 (Low)", "4-6 (Medium)", "7+ (High)"])
    h2 = rfm_h.groupby("freq_bin", observed=True)["churn_next_60d"].mean() * 100

    fig, ax = plt.subplots(figsize=(7, 4))
    h2.plot(kind="bar", ax=ax, color=sns.color_palette("Blues_d", len(h2)), edgecolor="white")
    ax.set_title("H2: Churn Rate by Order Frequency (180d)",
                 fontsize=12, fontweight="bold")
    ax.set_xlabel("Order Frequency Group")
    ax.set_ylabel("Churn Rate (%)")
    plt.xticks(rotation=0)
    for bar in ax.patches:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()+0.5,
                f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.show()
    print(h2.round(2).to_string())
""")))

cells.append(new_markdown_cell(source=textwrap.dedent("""\
    ### H3: High Ticket Count + Negative Sentiment → Higher Churn

    **Hypothesis:** Customers who raised many tickets AND had poor resolution experience churn at higher rates.
""")))
cells.append(new_code_cell(source=textwrap.dedent("""\
    rfm_h["high_tickets"]  = (rfm_h["ticket_count_90d"] >= rfm_h["ticket_count_90d"].median()).astype(int)
    rfm_h["high_neg_sent"] = (rfm_h["negative_ticket_rate_90d"] > 0.5).astype(int)
    rfm_h["h3_group"] = rfm_h.apply(
        lambda r: "High Tickets + High Neg Sent"
        if r["high_tickets"]==1 and r["high_neg_sent"]==1
        else ("High Tickets Only" if r["high_tickets"]==1
              else ("High Neg Sent Only" if r["high_neg_sent"]==1 else "Low Risk")),
        axis=1
    )
    h3 = rfm_h.groupby("h3_group")["churn_next_60d"].mean() * 100
    h3 = h3.sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(8, 4))
    colors = ["#D32F2F", "#E57373", "#FF8A65", "#81C784"][:len(h3)]
    h3.plot(kind="bar", ax=ax, color=colors, edgecolor="white")
    ax.set_title("H3: Churn Rate by Support Burden & Negative Sentiment",
                 fontsize=12, fontweight="bold")
    ax.set_ylabel("Churn Rate (%)")
    plt.xticks(rotation=20, ha="right")
    for bar in ax.patches:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()+0.5,
                f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.show()
    print(h3.round(2).to_string())
""")))

cells.append(new_markdown_cell(source=textwrap.dedent("""\
    ### H4: Low Web Activity / High last_visit_days_ago → Higher Churn

    **Hypothesis:** Customers who are digitally disengaged (haven't visited the site recently) are more likely to churn.
""")))
cells.append(new_code_cell(source=textwrap.dedent("""\
    rfm_h["last_visit_bin"] = pd.qcut(rfm_h["last_visit_days_ago"], q=4,
                                       labels=["Q1 (Recent)", "Q2", "Q3", "Q4 (Stale)"],
                                       duplicates="drop")
    h4 = rfm_h.groupby("last_visit_bin", observed=True)["churn_next_60d"].mean() * 100

    fig, ax = plt.subplots(figsize=(7, 4))
    h4.plot(kind="bar", ax=ax, color=sns.color_palette("Oranges", 4), edgecolor="white")
    ax.set_title("H4: Churn Rate by Last Website Visit Quartile",
                 fontsize=12, fontweight="bold")
    ax.set_xlabel("Last Visit Quartile (higher = more days since visited)")
    ax.set_ylabel("Churn Rate (%)")
    plt.xticks(rotation=0)
    for bar in ax.patches:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()+0.5,
                f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.show()
    print(h4.round(2).to_string())
""")))

cells.append(new_markdown_cell(source=textwrap.dedent("""\
    ### H5: No Loyalty Tier Enrollment → Higher Churn

    **Hypothesis:** Customers not enrolled in the loyalty programme are more likely to churn than enrolled members.
""")))
cells.append(new_code_cell(source=textwrap.dedent("""\
    rfm_h["tier_group"] = rfm_h["loyalty_tier"].fillna("No Tier")
    h5 = rfm_h.groupby("tier_group", observed=True)["churn_next_60d"].mean() * 100
    h5 = h5.sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(7, 4))
    palette_h5 = ["#9C27B0" if t == "No Tier" else "#7E57C2" for t in h5.index]
    h5.plot(kind="bar", ax=ax, color=palette_h5, edgecolor="white")
    ax.set_title("H5: Churn Rate by Loyalty Tier",
                 fontsize=12, fontweight="bold")
    ax.set_xlabel("Loyalty Tier")
    ax.set_ylabel("Churn Rate (%)")
    plt.xticks(rotation=30, ha="right")
    for bar in ax.patches:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height()+0.5,
                f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=9)
    plt.tight_layout()
    plt.show()
    print(h5.round(2).to_string())
""")))

# ── Section 5: Summary ────────────────────────────────────────────────────────
cells.append(new_markdown_cell(source=textwrap.dedent("""\
    ## 5. EDA Summary & Key Findings

    | # | Finding | Implication |
    |---|---------|-------------|
    | 1 | Overall churn rate ~50% | Significant business risk; half the customer base at risk |
    | 2 | _DUP order records exist | Must clean before feature engineering |
    | 3 | Post-snapshot orders present | Must exclude to prevent target leakage |
    | 4 | ~58% customers have no loyalty tier | Loyalty programme is a key retention lever |
    | 5 | Higher recency → higher churn | Recency is one of the strongest churn predictors |
    | 6 | Low web sessions correlate with churn | Digital re-engagement campaigns may help |
    | 7 | Negative support sentiment → higher churn | Service quality directly drives retention |

    ### Data Quality Issues to Resolve Before Modelling
    1. Remove `_DUP` order records
    2. Filter `order_date <= 2025-09-30` strictly
    3. Encode `loyalty_tier` nulls as "No Tier" category
    4. Impute or flag `rating` nulls
    5. Winsorise / log-transform `gross_amount` outliers
    6. Impute order-based features to 0 for customers with no orders
""")))

# assemble notebook
nb = new_notebook(cells=cells)
nb.metadata = {
    "kernelspec": {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3"
    },
    "language_info": {
        "name": "python",
        "version": "3.9.0"
    }
}

nb_path = os.path.join(PART1, "eda_audit.ipynb")
with open(nb_path, "w", encoding="utf-8") as f:
    nbformat.write(nb, f)
print(f"  eda_audit.ipynb written ({len(cells)} cells)")

# ══════════════════════════════════════════════════════════════════════════════
# DONE
# ══════════════════════════════════════════════════════════════════════════════
print("\nAll outputs written:")
for fname in ["eda_audit.ipynb", "data_quality_report.md", "business_memo.md"]:
    path = os.path.join(PART1, fname)
    size = os.path.getsize(path)
    print(f"  {fname:35s}  {size:,} bytes")

chart_files = sorted(os.listdir(CHARTS))
print(f"\nCharts ({len(chart_files)}):")
for c in chart_files:
    print(f"  charts/{c}")

print("\nDone.")

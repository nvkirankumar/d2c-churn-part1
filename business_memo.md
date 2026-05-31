# Business Memo: Customer Churn Risk – Initial Data Review

**To:** Senior Leadership / Retention Campaign Team
**From:** Data & Analytics
**Date:** May 20, 2026
**Subject:** Key Findings from Customer Behaviour Data Review – Action Required Before Campaign Launch

---

## Executive Summary

We have conducted a thorough review of customer purchase, support, and web-browsing data up to 30 September 2025. Our analysis covers **2,400 customers** across all city tiers and acquisition channels. We found that **46.96% of customers** are projected to stop purchasing in the next 60 days.

This memo summarises the most important findings and highlights four areas the business must investigate before any retention campaign is launched.

---

## Key Findings

### 1. Overall Churn is Significant — and Unevenly Distributed

46.96% of customers are at risk of churning in the next 60 days. However, the risk is not uniform:

- Customers acquired through **Google Search** show the highest churn rate at **50.4%**, suggesting some acquisition channels attract lower-quality leads.
- Customers who have **not purchased in a long time** (high recency) churn at **89.3%**, compared to only **9.8%** for recent purchasers. Simply put: the longer since their last order, the more likely they are to leave.

### 2. Nearly 57.8% of Customers Are Not in the Loyalty Programme

**1,386 customers (57.8%)** have no loyalty tier assigned. These customers churn at **48.3%** — noticeably higher than enrolled customers. The loyalty programme is clearly doing its job for enrolled members, but a large portion of the customer base is not benefiting from it.

### 3. Support Experience is a Churn Driver

Customers who raise multiple support tickets AND receive poor resolution (negative sentiment) churn at materially higher rates. Issues related to damaged items, late deliveries, and payment problems dominate the ticket queue. When these issues go unresolved or are handled poorly, customers do not return.

### 4. Digital Disengagement Precedes Churn

Customers who have not visited the website in a long time and have low browsing activity in the past 30 days are significantly more likely to churn. This digital footprint is a leading indicator — customers "go quiet" online before they stop purchasing entirely.

---

## Four Things to Investigate Before Launching a Retention Campaign

### Investigation 1: Are We Reaching the Right Customers?

Our data contains **12 duplicate order records** (order IDs ending in `_DUP`, affecting 11 unique customers) and **1,872 orders recorded after the analysis cut-off date of 30 September 2025** (affecting 1,273 customers). If these errors exist in the operational systems we use to identify customers for a campaign, we risk contacting the wrong people, or missing those most at risk. The data must be cleaned and validated before any campaign list is generated.

### Investigation 2: Why Are 57.8% of Customers Not in the Loyalty Programme?

**1,386 out of 2,400 customers (57.8%)** have no loyalty tier assigned. Unenrolled customers churn at **48.3%**, compared to **37.1%** for Platinum members and **40.8%** for Gold members — a gap of up to 11 percentage points. The loyalty programme is one of our strongest retention tools, yet the majority of our customer base is not enrolled. We need to understand: Are these customers unaware of the programme? Were they never offered it? Or did they opt out? The answer determines whether the campaign should focus on enrolment, win-back, or something else entirely.

### Investigation 3: Are High-Value Customers Being Treated Differently?

**429 orders (5.3% of valid orders) exceed the IQR upper fence of ₹1,659**, with the highest single order at **₹24,789** — nearly 33x the median order value of ₹598. These outlier transactions could represent bulk buyers, gifting occasions, or even data errors. Before offering blanket discounts in a retention campaign, we should verify whether our highest spenders have different churn dynamics and tailor the offer accordingly — otherwise we risk devaluing the brand to customers who were never going to leave anyway.

### Investigation 4: Is the Support Function Ready for a Campaign?

**1,921 support tickets** have been raised across **1,247 customers** (52% of the base). The top three issue types — late deliveries (377 tickets), refund delays (345 tickets), and general queries (324 tickets) — all carry negative average sentiment scores, with refund delays being the most negative at **-0.65**. Customers with high ticket volumes churn at **48.3%**. If a retention campaign drives re-engagement but these underlying service issues remain unresolved, we will simply re-acquire customers who will churn again within weeks. Any campaign must be coordinated with an improvement in service quality.

---

## Priority Matrix

| Investigation | Urgency | % Churners Affected | Recommended Timeline |
|---|---|---|---|
| 1. Data Quality (duplicates & date errors) | High — campaign list integrity depends on it | 100% (all campaign targeting is downstream of clean data) | **Immediate** |
| 2. Loyalty Programme Gaps | High — largest single retention lever untapped | 57.8% of all customers (1,386) have no tier; 48.3% of them are churning | **Immediate** |
| 4. Support Readiness | Medium-High — re-engaged customers will churn again without service fix | 52% of customers have raised tickets; top 3 issue types all have negative sentiment | **30 days** |
| 3. High-Value Customer Segmentation | Medium — protects revenue but not a blocker | 5.3% of orders are outliers; affects campaign offer design for top spenders | **60 days** |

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

---

## Recommended Launch Sequence

1. **First — Investigation 1 (Data Quality):** Clean the orders dataset of all `_DUP` records and post-snapshot dates before any other work begins, because every downstream analysis, campaign list, and model feature depends on a validated data foundation.

2. **Second — Investigation 2 (Loyalty Programme Gaps):** Establish why 1,386 customers have no loyalty tier and build an enrolment pathway alongside the campaign, since enrolled customers churn at rates up to 11 percentage points lower and enrolment costs less than win-back.

3. **Third — Investigation 4 (Support Readiness):** Audit and triage the top three support issue types (late delivery, refund delay, general query) before campaign launch, because driving re-engagement into a broken service experience will simply accelerate a second churn cycle.

4. **Fourth — Investigation 3 (High-Value Segmentation):** Analyse the 429 outlier-value orders and design differentiated offers for high-spend customers, ensuring the campaign avoids unnecessary discounting to customers who are already loyal or who represent a distinct buying behaviour (bulk, gifting) that needs a tailored message.

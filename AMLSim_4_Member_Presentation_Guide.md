# AMLSim Project Presentation Guide

## Four-member division

Use this guide alongside `AMLSim_Data_Science_Analytics_Project.ipynb`. The notebook is divided by topic below; the dashboard explanation in Section 11 is also split across all four members.

| Member | Main notebook sections | Dashboard explanation | Main responsibility |
|---|---|---|---|
| **Member 1** | 0–3: setup, business understanding, lifecycle roadmap, data collection | Page 1: AML Overview and KPI cards | Introduce the problem, dataset and overall dashboard |
| **Member 2** | 4–6: data understanding, cleaning, feature engineering | Page 2: Fraud and Transaction Analysis | Explain data quality and how account behavior features are created |
| **Member 3** | 7–9: statistics, EDA, business analytics case study | Page 3: Account & Balance Analysis | Explain evidence, model ranking and analyst workload |
| **Member 4** | 10, 12–14: experiment design, deployment, conclusion, appendix | Dashboard storyline, Streamlit dashboard and proposed improvements | Explain how findings become a controlled business action |

The page-specific Python reproductions belong to the member presenting that dashboard page. Member 4 closes the dashboard story after Members 1–3 have explained their pages.

---

## Member 1 — Business problem, data and AML Overview

### Notebook coverage

- **Section 0:** Introduce the project and reproducibility setup.
- **Section 1:** Explain why suspicious activity is rare and why review prioritization matters.
- **Section 2:** Walk through the data science lifecycle roadmap.
- **Section 3:** Describe the AMLSim sample files and how the simulator produces transaction data.

### Dashboard coverage: Page 1 — AML Overview

Explain the four KPI/filter cards and the four charts:

- KPI cards: **Total Counts 10K**, **Fraud Transactions 1.719K**, **Total Transactions 1.323234M**, and the **IS_FRAUD=True** filter.
- Transaction type: TRANSFER, about 1.7K in the screenshot.
- Account label donut: True **1.69K (16.85%)**, False **8.32K (83.15%)**.
- Timeline: volume rises from about 5K and then sits around 6.5K–7K over the displayed steps.
- Alert type: cycle about 940 and fan_in about 780.

### Suggested speaking outline

> “Our project asks how a bank can prioritize suspicious-account reviews when suspicious behavior is rare. In the AMLSim CSV sample, there are 1,446 accounts, 73 suspicious accounts, 121,457 transfers and 65 suspicious transfers. That is about 5.05% of accounts and 0.054% of transfers. We use a data science workflow to turn the simulator’s raw transfers into account behavior features and a review ranking. The first dashboard page gives a high-level view of population size, labels, time and alert types. Its KPI cards help establish the view’s filter context before anyone interprets the charts.”

### Handoff to Member 2

> “Now that we have the business question and a view of the dashboard, Member 2 will explain what was checked and prepared in the CSV data.”

---

## Member 2 — Data quality, cleaning and features

### Notebook coverage

- **Section 4:** Explain dataset shape, columns, missingness and class balance.
- **Section 5:** Explain cleaning choices, duplicate checks, type handling and validation.
- **Section 6:** Explain account-level sending, receiving, counterparties, value and net-flow features.

### Dashboard coverage: Page 2 — Fraud and Transaction Analysis

Explain the six charts and their analytical purpose:

- Transaction value by fraud label: the screenshot shows about 154bn for False and near zero for True.
- Alert counts by type: cycle is higher than fan_in in the displayed view.
- Suspicious transaction counts over time: volatile, roughly 2–17 per step.
- Transaction value by type: TRANSFER is the shown type.
- Accounts by country: US is the shown country, about 1.7K.
- Value versus transaction count by label: ordinary transactions dominate the scale; suspicious activity sits near the origin.

### Suggested speaking outline

> “Before modeling, we checked the data at its correct grain. Transactions have a unique transaction ID, and we verified sender and receiver IDs against the account table. We removed unusable empty fields and kept personal data out of model features. We then summarized transactions per account: outgoing and incoming counts, distinct counterparties, amounts and net flow. These features describe patterns such as many senders paying one receiver, which a single transaction amount cannot describe. Page 2 shows why count and value should be read together: a rare suspicious class can be visually hidden by ordinary transaction value.”

### Handoff to Member 3

> “With the data checked and account behavior summarized, Member 3 will show what the analysis found and how model results translate into review capacity.”

---

## Member 3 — Statistical evidence, EDA and business analytics

### Notebook coverage

- **Section 7:** Explain descriptive summaries, hypothesis tests and confidence intervals.
- **Section 8:** Compare suspicious and ordinary behavior, alert typologies and time patterns.
- **Section 9:** Present KPIs, model ranking, segments, workload and business impact.

### Dashboard coverage: Page 3 — Account & Balance Analysis

Explain the four charts:

- Value by initial balance: screenshot activity is concentrated around balances 150–400.
- Suspicious label, balance and account ID scatter: points span the balance range without an obvious cluster.
- Average initial balance by label: both bars appear around 280.
- Value by receiver account: a few displayed receiver IDs near 9,980–10,000 have large totals, with bars near 0.5bn.

### Results to present

The executed notebook’s out-of-fold ranking gives these workload results:

| Review workload | Accounts reviewed | Suspicious accounts found | Coverage of 73 suspicious accounts | Queue precision |
|---:|---:|---:|---:|---:|
| 5% | 73 | 25 | 34.2% | 34.2% |
| 10% | 145 | 40 | 54.8% | 27.6% |
| 20% | 290 | 54 | 74.0% | 18.6% |

At 5% workload, the simple busiest-account rule catches 8 suspicious accounts, compared with 25 for the model ranking. The stated 35% coverage target at 5% workload is narrowly missed in this run; report the computed result rather than claiming the target was met.

### Suggested speaking outline

> “We evaluated behavior as a review-prioritization problem, not as an automatic accusation. At a 5% review capacity, the out-of-fold Random Forest ranking identifies 25 of the 73 suspicious accounts, for 34.2% coverage and 34.2% precision. At 20% review capacity, it finds 54 of 73, or 74.0% coverage. The busiest-account benchmark finds only 8 at 5%, so raw activity alone is a weaker guide in this sample. On the balance page, the visual message is that balance alone does not clearly separate suspicious accounts; receiver concentration should be checked with counterparties and flow context.”

### Handoff to Member 4

> “These are retrospective results on simulated labels. Member 4 will explain how to test a real workflow safely and what should be monitored before using a ranking operationally.”

---

## Member 4 — Experiment, deployment and project close

### Notebook coverage

- **Section 10:** Explain the proposed A/B experiment and distinguish observational ranking comparisons from a true randomized pilot.
- **Section 12:** Explain analyst-capacity thresholds, monitoring and human review.
- **Sections 13–14:** Summarize findings, limitations, glossary and references.

### Dashboard coverage: Part 4 — Storyline and Streamlit dashboard

Tie the three pages together:

1. **Overview:** establish filter context and overall volume.
2. **Where patterns appear:** inspect transaction type, alert type, country and time.
3. **Who may be involved:** inspect balances, receivers and account flow.
4. **What to do:** prioritize leads for human investigation and monitor results.

Explain that `dashboard.py` provides transaction-type and date filters, four KPI cards, a transaction amount histogram, volume/value trends, alert and SAR tables, a transaction explorer and CSV download. Proposed improvements are a counterparty-versus-net-flow scatter with suspicious accounts highlighted, and a ranked account table with model risk scores.

### Suggested speaking outline

> “The offline comparison is not a causal A/B test because the ranked queues overlap and were not randomly assigned. A real pilot should predefine the primary outcome—confirmed suspicious accounts per reviewed account—then randomize eligible cases or investigation batches, preserve existing controls and track false alarms and analyst hours. The model should first run in shadow mode. Analysts must review every lead; the system must never file a SAR automatically. Since AMLSim is synthetic, the results are an educational benchmark and must be validated on real, matured outcomes before operational use.”

### Closing statement

> “The project shows how transaction data can support a more focused review queue, while keeping investigators responsible for decisions. A flagged account is a lead for investigation, not evidence of a crime.”

---

## Presenter notes: dashboard figures and CSV results

The screenshot figures are visible dashboard values; notebook results are computed from the workspace sample CSVs. They do not match in scale. For example, the overview screenshot shows **1.323234M** transactions, while the sample CSV has **121,457**; the screenshot shows **1.719K** fraud transactions, while the CSV has **65** suspicious transfers. The screenshot’s page 2 shows about **154bn** in non-fraud value, while the CSV sums to about **65.7M**. Do not present these as if they were calculated from the same population. If asked, explain that the screenshots and the supplied sample CSV appear to represent different dashboard data or filter contexts.

## Quick rehearsal order

1. Member 1: problem, data, overview.
2. Member 2: quality, preparation, behavior features, transaction analysis.
3. Member 3: evidence, model workload, account and balance analysis.
4. Member 4: dashboard storyline, experiment, safeguards and conclusion.

Keep the message consistent across all four speakers: **use analytics to prioritize limited human review; do not treat a model flag as proof.**

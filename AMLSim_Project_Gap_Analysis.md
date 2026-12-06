# AMLSim Project Gap Analysis

## Scope and evidence reviewed

The audit used the original `AMLSim_Data_Science_Analytics_Project.ipynb` (56 cells, sections 0?14), its rendered HTML, the complete `AMLSim-master/outputs/sample` CSV set, `dashboard.py`, simulator configuration/parameter files, all three dashboard screenshots, existing `outputs_notebook` tables/figures, the four-member presentation guide, and all 29 entries in `DSAA_CP.zip` (seven notebooks, six DOCX reports, reference datasets and model files).

The ZIP is a credit-risk/fair-lending project, not AMLSim data. It was used only to compare workflow structure and validation practices. Its loan variables, Census proxy analysis, conclusions and model claims were not transferred into AMLSim.

## Reference project workflow (seven notebooks)

| Reference notebook | Purpose and workflow | Structural/methodological lesson used |
|---|---|---|
| `01_data_collection_cleaning.ipynb` | Collects accepted/rejected loan samples and performs initial source-specific cleaning. | Document sources, grain, sampling and transformations before analysis. |
| `02_census_data_and_integration.ipynb` | Cleans Census income/race tables and joins ZIP3-level area aggregates to loan records. | Treat integration keys and join coverage as explicit validation steps. |
| `03_validation.ipynb` | Audits remaining missing values, before/after quality, category consistency and top-coded values. | Validate intermediate outputs before moving forward. |
| `04_step3_fixes.ipynb` | Repairs issues found during validation and rebuilds merged outputs. | Record verifiable corrections and rerun dependent steps. |
| `05_EDA_notebook.ipynb` | Profiles outcomes; analyzes risk drivers, pricing, approval, neighborhood associations and policy levers; previews leakage. | Organize EDA around decision questions and show uncertainty/sample sizes. |
| `06_feature_engineering.ipynb` | Defines resolved-loan population and train/test split; screens leakage; engineers/encodes/selects features; emits model, audit and approval tables. | Separate predictors from protected-group audits and apply training-only preprocessing. |
| `07_model_validation_and_fairness_audit.ipynb` | Compares models on validation data, chooses a threshold, evaluates a held-out test set, and audits group outcomes. | Keep a final test population untouched and distinguish predictive utility from fairness review. |

The accompanying six reports cover: problem formulation; source/method/variable limitations; cleaning and validation; feature definitions and leakage control; EDA findings; and statistical results/assumptions. Their credit-domain conclusions are not evidence about AMLSim.

## Existing AMLSim analysis: section mapping

| Original section | Current content | New home |
|---|---|---|
| 0 | Setup and reproducibility | All five notebooks, with a portable independent setup |
| 1 | Business understanding and review objective | Notebook 1 |
| 2 | Data science lifecycle roadmap | Notebook 1 |
| 3 | AMLSim source and data collection | Notebook 1 |
| 4 | Schema, grain and class balance | Notebook 2 |
| 5 | Cleaning and quality checks | Notebook 2 |
| 6 | Account feature engineering and leakage audit | Notebook 2 |
| 7 | Statistical analysis and intervals | Notebook 3 |
| 8 | EDA, alert types, time and network illustration | Notebook 3 |
| 9 | Model comparison, workload, KPIs, segments and business impact | Notebook 3 |
| 10 | Experiment design and simulated test mechanics | Notebook 4 |
| 11 | Dashboard descriptions and Python reproductions | Notebook 5, with presenter-by-presenter assignment |
| 12 | Deployment and monitoring | Notebook 4 |
| 13 | Conclusion and limitations | Notebook 4 |
| 14 | Data dictionary, glossary and course checklist | Notebook 4 |

The presentation guide allocation is retained: Member 1 presents Notebook 1 and dashboard Page 1; Member 2 presents Notebook 2 and Page 2; Member 3 presents Notebook 3 and Page 3; Member 4 presents Notebook 4 and the integrated dashboard storyline. Notebook 5 is a separate shared rehearsal guide.

## Main gaps and corrections

### Evidence and data quality

- The account and transfer denominators were easy to conflate. The supplied CSVs contain 1,446 accounts, 73 `prior_sar_count` account labels, 121,457 transfers and 65 `is_sar` transfers. Those are distinct grains: 5.05% of accounts versus 0.054% of transfers.
- A cross-file discrepancy was not documented in the original analysis: `alert_accounts.csv` contains all 73 account-label IDs, but `sar_accounts.csv` has 72 unique account IDs and omits account 900. The 65 suspicious transfer rows are a separate count. The new data-quality notebook exposes this mismatch rather than repairing it silently.
- `cash_tx.csv` is an empty table with headers. `tx_behavior_id` is an all-empty account column. Neither supports analysis in this sample.
- The transaction table has 121,457 rows, no duplicate transaction IDs/full rows and no missing transaction cells. Sender and receiver IDs resolve to accounts; `tx_log.csv` has the same row count and amounts. Amounts are nonnegative, with no self-transfers. No records were removed for being unusually active or for a statistical outlier rule.
- The original notebook?s Section 11 says no Page 1 image was supplied. This is incorrect: `assets/dashboard/01_aml_overview.jpeg` exists. Notebook 5 now includes all three screenshots.

### Analytical rigor and unsupported claims

- Account features aggregate the full simulation window. The notebook now labels the task retrospective and explains that a deployment feature set must be rebuilt using only past information.
- Stratified account-level cross-validation keeps labels out of each fold?s estimator, but does not provide a time-forward or independent-network evaluation. Accounts share edges in a graph-derived dataset; this can make random-fold scores optimistic.
- The Random Forest is class-weighted. Its OOF scores are used for ordering, not interpreted as calibrated probabilities. The analysis reports ROC-AUC, average precision, precision, recall, and capacity-specific queue metrics.
- Mann?Whitney tests compare ranks/distributions, not necessarily medians. Holm correction is applied, but network dependence weakens the usual independent-observation interpretation. Results are explicitly exploratory, not causal.
- The 5% queue covers 25/73 labeled accounts (34.2%), so the stated 35% target is missed. The 20% queue covers 54/73 (74.0%) and meets the 70% target. A degree-only queue finds 8/73 at 5%. Results are computed, not presented as guarantees.
- The existing notebook did not include an amount-only ablation. The revised text avoids claiming that model gains are specifically ?beyond transaction amount?; the observed comparator is degree-only.
- The model-vs-degree comparison is retrospective and overlapping, not randomized. The randomized arrays in the experiment section are synthetic mechanics demonstrations, not AMLSim or operational results.
- Analyst durations and wage/cost figures are assumptions. They are labeled as sensitivity inputs, not realized savings.
- A suspicious ranking is a lead for human review, not proof of crime. There is no automated SAR filing recommendation.

### Dashboard scale discrepancy

The presentation guide?s screenshot figures (1.323234M transfers, 1.719K fraud transfers and about 154bn non-fraud value) do not match the supplied CSV sample (121,457 transfers, 65 suspicious transfers, about 65.7M total transaction value). Notebook 5 keeps screenshot readings separate from recomputed CSV outputs and calls out the unknown population/filter mismatch. No attempt was made to force a match.

## New structure and scope

Exactly five new notebooks are provided. Each locates the sample data from the project root or a subfolder, creates a clean-kernel state and explains its business question, methods, output interpretation, limitations and viva wording. No shared module was added because the repeated setup and feature code is short enough to inspect directly in each notebook. The original notebook, source datasets and presentation guide were not replaced.

# AMLSim Project Validation Report

## Execution summary

All five new notebooks were executed top-to-bottom in separate fresh Python kernels from the project root using `nbclient`. They completed without notebook cell exceptions. Python plots rendered and output tables were produced. Each notebook has executed code-cell outputs saved in its `.ipynb` file.

| Notebook | Code cells executed | Result |
|---|---:|---|
| `01_Business_Understanding_and_Data_Collection.ipynb` | 5 | Passed |
| `02_Data_Understanding_Cleaning_and_Feature_Engineering.ipynb` | 9 | Passed |
| `03_Statistical_Analysis_EDA_and_Business_Analytics.ipynb` | 16 | Passed |
| `04_Model_Evaluation_Experiment_Design_and_Deployment.ipynb` | 9 | Passed |
| `05_Dashboard_Analysis_and_Presentation_Guide.ipynb` | 6 | Passed |

The first kernel launch initially hit the managed Windows ACL restriction on Jupyter?s runtime file. Redirecting the runtime and IPython profile into workspace-local folders allowed execution. This did not affect notebook results. Notebook execution required enabling Jupyter?s insecure-write fallback because the workspace filesystem does not allow Jupyter to change runtime file ACLs. The generated `.jupyter_runtime/` and `.ipython/` folders are execution support, not analysis modules.

## Recomputed data checks

- Accounts: **1,446**; account labels from `prior_sar_count`: **73** (5.05%).
- Transfers: **121,457**; suspicious transfers from `is_sar`: **65** (0.054%, about 1 in 1,869).
- `alert_accounts.csv`: 73 rows / 73 unique accounts, matching all account-label IDs.
- `sar_accounts.csv`: 72 unique account IDs; account **900** is missing relative to the other account-label sources. This is documented as unresolved.
- `transactions.csv`: 8 columns; 0 missing cells; 0 duplicate transaction IDs; 0 full-row duplicates.
- Sender and receiver IDs all exist in the accounts table. Transaction/log row counts match and amounts match. No negative amounts or self-transfers were found.
- An IQR check flagged zero transaction values, while 621 values were under 100. They were retained; low value alone is not an error.
- `cash_tx.csv` is empty (0 data rows). `tx_behavior_id` is all missing. `close_dt` is a placeholder in the supplied account table.

## Model and workload outputs

Five-fold stratified account-level CV produced:

| Model | ROC-AUC (mean ? SD) | Average precision | Precision | Recall |
|---|---:|---:|---:|---:|
| Logistic Regression | 0.776 ? 0.031 | 0.341 ? 0.096 | 0.103 ? 0.010 | 0.645 ? 0.112 |
| Random Forest | 0.865 ? 0.033 | 0.429 ? 0.082 | 0.332 ? 0.072 | 0.426 ? 0.093 |

Out-of-fold workload calculations:

| Queue share | Accounts reviewed | Labeled accounts found | Coverage of 73 | Queue precision |
|---:|---:|---:|---:|---:|
| 5% | 73 | 25 | 34.2% | 34.2% |
| 10% | 145 | 40 | 54.8% | 27.6% |
| 20% | 290 | 54 | 74.0% | 18.6% |

The simple degree-only comparison found 8, 19 and 31 labels at 5%, 10% and 20% capacity. The project?s 35% top-5% target is **not met**; its 70% top-20% target is met. These are synthetic, retrospective results. Random account folds do not test temporal or cross-network generalization, and the transaction graph connects accounts across folds.

## Dashboard reconciliation

The guide?s screenshot reports 1.323234M transactions and 1.719K suspicious transactions; supplied CSVs report 121,457 and 65. The screenshot?s approximately 154bn non-suspicious value also differs from the sample CSV?s approximately 65.7M total value. The screenshots and CSVs are therefore reported separately. All three screenshot files exist, including Page 1.

## Optional tools and remaining validation limits

- `statsmodels` was unavailable. Notebook 4 handled this as optional and omitted only the approximate power/sample-size computation; the random-demo tests still ran. The randomized demo?s outcomes are explicitly marked simulated, not AMLSim evidence.
- `plotly`/`streamlit` were unavailable, so the live dashboard app was not launched. Its source was inspected; Notebook 5?s static reproductions executed successfully.
- No temporal holdout, independent AMLSim seed, real bank data or matured investigator-confirmed outcome is supplied. A randomized operational pilot remains a proposal, not a completed experiment.
- The synthetic source supports an educational review-ranking workflow only. Do not interpret a flag as evidence of crime or file a report automatically.

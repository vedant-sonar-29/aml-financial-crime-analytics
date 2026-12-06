# AMLSim Project Run Guide

## Files and data location

Keep the supplied folder layout intact. The five notebooks search the current folder and its parents for:

`AMLSim-master/outputs/sample/transactions.csv`

They read the remaining AMLSim sample tables from the same directory. Run Jupyter from the project root (`AMLSim-master` in the supplied workspace) or a subfolder beneath it. Paths do not depend on a user-specific absolute directory.

## Requirements

The notebooks use Python 3 with `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`, `seaborn`, `networkx`, Jupyter and `nbformat`. They were executed in the available Python 3.13 environment. `statsmodels` is optional: Notebook 4 catches its absence and still runs, but skips the optional formula-based sample-size calculation. Plotly and Streamlit are not needed to execute the notebooks.

The separate `AMLSim-master/dashboard.py` app uses Streamlit and Plotly. Those packages were not available in the execution environment, so the app itself was not launched as part of notebook validation. Notebook 5 explains the existing app and reproduces its main static views with Matplotlib/Seaborn.

## Recommended sequence

1. Open `01_Business_Understanding_and_Data_Collection.ipynb` for the problem framing and source inventory.
2. Open `02_Data_Understanding_Cleaning_and_Feature_Engineering.ipynb` for data checks and features.
3. Open `03_Statistical_Analysis_EDA_and_Business_Analytics.ipynb` for statistics, EDA and workload results.
4. Open `04_Model_Evaluation_Experiment_Design_and_Deployment.ipynb` for evaluation, proposed pilot and monitoring.
5. Open `05_Dashboard_Analysis_and_Presentation_Guide.ipynb` for the four-member dashboard rehearsal.

Each notebook runs independently from a fresh kernel; later notebooks rebuild the needed account features/model inputs from the CSVs rather than depending on variables left by an earlier notebook. Run cells top to bottom. Model notebooks repeat cross-validation to remain independently runnable.

## Outputs

Notebook-generated tables and figures are written to `outputs_notebook/` and `outputs_notebook/figures/`. These are analysis outputs, not source data. Rerunning notebooks refreshes same-named generated CSVs and figures. The input CSVs remain unchanged.

## Reading results correctly

- Keep account-level and transfer-level counts separate.
- Treat model metrics as retrospective results on synthetic labels.
- Top-k scores are rankings, not calibrated probabilities.
- Do not describe the model-vs-degree comparison as an A/B test.
- Dashboard screenshot figures and CSV-derived figures come from different scales/populations in the supplied materials; label each source when presenting.
- A model flag is a human-review lead, not proof of suspicious conduct.

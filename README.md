# AML Financial Crime Analytics

[![CI/CD](https://github.com/YOUR-USERNAME/aml-financial-crime-analytics/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/YOUR-USERNAME/aml-financial-crime-analytics/actions/workflows/ci-cd.yml)

Anti-money-laundering analytics on synthetic bank transactions, built on the
[IBM AMLSim](https://github.com/IBM/AMLSim) simulator: a five-notebook data science study,
a Streamlit monitoring dashboard, an MLflow-tracked account-risk model, and a CI/CD pipeline
that tests, packages and ships all of it from GitHub.

> All data is synthetic. Alerts and SAR flags are simulation outputs, not proof of real-world
> financial crime.

> Replace `YOUR-USERNAME` in the badge above with your GitHub username.

## What is in the repository

| Part | Where | What it is |
|---|---|---|
| Notebooks | `01_…` to `05_…ipynb`, `AMLSim_Data_Science_Analytics_Project.ipynb` | Business understanding, cleaning and features, statistics and EDA, model evaluation and deployment, dashboard analysis |
| Reports | `AMLSim_*.md`, `AMLSim_Data_Science_Analytics_Project.html` | Presentation guide, gap analysis, validation report, run guide |
| Dashboard | `AMLSim-master/dashboard.py` | Streamlit app over the simulator sample in `AMLSim-master/outputs/sample` |
| Simulator | `AMLSim-master/` | IBM AMLSim (Java + Python), parameter files, bundled MASON jar |
| MLflow flow | `ml/` | Feature engineering, training, experiment tracking, model registry, scoring, quality gate |
| Tests | `tests/` | Dashboard, features, MLflow and quality-gate tests |
| CI/CD | `.github/workflows/ci-cd.yml`, `Dockerfile` | Pipeline and container image. Design and reasoning: [docs/CICD.md](docs/CICD.md) |

## Quick start

Requires Python 3.12.

```bash
# Dashboard
pip install -r requirements-dashboard.txt
streamlit run AMLSim-master/dashboard.py        # http://localhost:8501

# Or in Docker
docker compose up --build

# Train, track and register models with MLflow, then check the quality gate
pip install -r requirements-ml.txt
python -m ml.train --output-json mlflow-summary.json
python -m ml.gate  --summary mlflow-summary.json
python -m ml.score --top-k 10                    # rank accounts with the registered champion
mlflow ui --backend-store-uri sqlite:///mlflow.db   # browse runs and model versions

# Run exactly what CI runs
pip install -r requirements-dev.txt
ruff check .
python -m pytest --cov=ml
```

## CI/CD in one picture

```
pull request ──► Lint ┐
                 Unit tests ┤
                 Model training + quality gate ┼──► Docker image (build, smoke test)
                 Simulator (Java) ┤
                 Simulator (legacy Python) ┘
push to main ──► the same, then ──► publish image to GHCR ──► Deploy
tag v1.2.0   ──► the same, then ──► publish image 1.2.0
```

Nothing is published or deployed unless every check passes. Setup steps, the reasoning behind
each choice and a demo script are in [docs/CICD.md](docs/CICD.md).

## Credits

Simulator: IBM AMLSim (Apache 2.0, see `AMLSim-master/LICENSE`).

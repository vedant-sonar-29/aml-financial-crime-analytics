# Image for the AMLSim financial-crime analytics dashboard.
# Same interpreter version as CI (3.12) so "works in CI" means "works in the image".
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STREAMLIT_SERVER_HEADLESS=true \
    STREAMLIT_BROWSER_GATHER_USAGE_STATS=false \
    PORT=8501

WORKDIR /app

# Dependencies first: this layer is reused until requirements-dashboard.txt changes.
COPY requirements-dashboard.txt .
RUN pip install -r requirements-dashboard.txt

# Only what the dashboard reads at runtime: the script and its five CSV inputs.
COPY AMLSim-master/dashboard.py ./dashboard.py
COPY AMLSim-master/outputs/sample/transactions.csv \
     AMLSim-master/outputs/sample/accounts.csv \
     AMLSim-master/outputs/sample/alert_transactions.csv \
     AMLSim-master/outputs/sample/alert_accounts.csv \
     AMLSim-master/outputs/sample/sar_accounts.csv \
     ./outputs/sample/

# Never run the web server as root.
RUN useradd --create-home --uid 10001 appuser
USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/_stcore/health', timeout=4)"

# Hosting platforms (Render, Railway, Cloud Run...) inject PORT; 8501 is the local default.
CMD ["sh", "-c", "exec streamlit run dashboard.py --server.port=${PORT} --server.address=0.0.0.0"]

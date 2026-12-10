# Finance BI Project

**Developed by Gellért P. Barcai**

An end-to-end financial data ingestion, AI sentiment analysis, forecasting, and Business Intelligence pipeline. The system collects market data and financial news, runs NLP sentiment analysis, anomaly detection, and time-series forecasting, and exposes the processed signals for real-time visualization.

---

## Key Features & Architecture

- **Market & News Ingestion:** Automated collection of S&P 500 stock data (`yfinance`) and financial news headlines (`NewsAPI`).
- **AI & Quantitative Analysis:**
  - **Sentiment Analysis:** GPU-accelerated financial text classification using `ProsusAI/finbert` (PyTorch / Transformers) and Google Gemini.
  - **Anomaly Detection:** Unsupervised outlier detection on market movements via `scikit-learn` (`IsolationForest`).
  - **Forecasting & Signals:** Statistical time-series forecasting (`ARIMA`) combined with composite trading signal generation.
- **Backend & Storage:** Containerized Python services (`FastAPI`, `uvicorn`) backed by `MongoDB` for persistent storage.
- **BI & Visualization:** Exposed via Cloudflare Tunnel / REST endpoints for live **Power BI** dashboards.

---

## Tech Stack

- **Language & Core:** Python 3.11+
- **AI / ML:** PyTorch, Hugging Face Transformers (`ProsusAI/finbert`), Google GenAI SDK, scikit-learn, statsmodels
- **Backend & Database:** FastAPI, Uvicorn, MongoDB (`pymongo`), Pandas
- **Infrastructure:** Docker, Docker Compose, Cloudflare Tunnel
- **Analytics:** Microsoft Power BI

---

## Prerequisites

- [Docker](https://docs.docker.com/get-docker/) & [Docker Compose](https://docs.docker.com/compose/install/)
- **GPU Drivers** (for local GPU-accelerated AI inference):
  - **NVIDIA:** GeForce Game Ready / Studio Driver + [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)
  - **AMD:** AMD Software: Adrenalin Edition (and ROCm on Linux)
- API credentials for **MongoDB**, **Google Gemini**, and **Hugging Face**.

---

## Setup & Installation

1. **Clone the repository (`main` branch):**
   git clone -b main [https://github.com/](https://github.com/)<your-username>/finance_websocket.git
2. **Navigate to the project directory:**
   cd ~/finance_websocket/finance_websocket
3. **Create your own environment configuration:**
    cp .env.example .env
4. **Configure environment variables:**
    open .env and fill your own credentials
5. **Build and start the sevices:**
    docker compose up -d --build
6. **Verify running containers:**
    docker compose ps

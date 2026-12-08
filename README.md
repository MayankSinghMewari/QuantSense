# QuantSense
An end-to-end AI-powered stock analysis plateform that monitors markets, news and social sentiment in real-time to generate intelligent Buying/ selling/  holding signals across short, min and long term horizons. build on a production grade cloud infrastructure.


<div align="center">

# 🚀 QuantSense
### AI-Powered Stock Market Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)](https://python.org)
[![MongoDB](https://img.shields.io/badge/MongoDB-4.x-green?style=for-the-badge&logo=mongodb)](https://mongodb.com)
[![AWS](https://img.shields.io/badge/AWS-Cloud-orange?style=for-the-badge&logo=amazonaws)](https://aws.amazon.com)
[![Status](https://img.shields.io/badge/Status-In%20Development-yellow?style=for-the-badge)]()

> An end-to-end cloud-native financial intelligence platform that monitors markets, news and social sentiment in real-time to generate intelligent Buy/Sell/Hold signals across short, mid and long-term horizons.

</div>

---

## 🧠 What is QuantSense?

QuantSense is a full-stack AI trading signal platform built on production-grade cloud infrastructure. It continuously monitors **100+ Indian & US stocks**, processes market data, scrapes financial news and social sentiment, and delivers high-confidence trading signals with risk scores.

---

## ⚙️ Architecture
Data Sources → Pipeline → ML Engine → Signal Generator → FastAPI → React Dashboard
yfinance      Fetch       LSTM         Buy/Sell/Hold     REST      SaaS Product
NSE India     Clean       XGBoost      Confidence %      Auth      Stripe Billing
News/Reddit   Store       FinBERT      Risk Score        Rate      Grafana Monitor
MongoDB     NLP Sentiment                  Limit

---

## 🚀 Deploying

The dashboard and the API deploy separately, because they have very different
needs: the dashboard is a static bundle, while the API needs a long-lived
container with real memory.

| Piece | Host | Notes |
|---|---|---|
| React dashboard | **Vercel** | `vercel.json` builds `dashboard/` to `dashboard/build` |
| Signals API | **Vercel** (Python function) | `api/index.py` mounts the API under `/api` |
| Database | **MongoDB Atlas** | Free tier is enough for 100 tickers of OHLC |

Both halves sit on one origin, so the dashboard calls `/api/...` with no CORS
to configure and no second host to keep awake. The `Dockerfile` is still there
for running the API as a container (Render, Cloud Run, a VM) if you outgrow a
serverless function.

### Serving is not training

`requirements-serve.txt` (and `api/requirements.txt` for the function) is what
the API actually imports: FastAPI, pymongo, pandas, numpy and xgboost — about
172MB. TensorFlow, PyTorch and Transformers are *training* dependencies; the
LSTM and FinBERT run in the pipeline and write their output to MongoDB, so
inference never loads them.

Models are saved with `model.save_model()` in XGBoost's own JSON format rather
than pickled. A pickled `XGBClassifier` can only be read back where
scikit-learn and scipy are installed — 150MB of dependencies to call
`predict` — and unpickling executes code. The native format needs only
xgboost, and the files are around 40KB each.

### Environment

| Variable | Where | Meaning |
|---|---|---|
| `MONGO_URL` | API | Atlas connection string |
| `ALLOWED_ORIGINS` | API | Comma-separated; defaults to `*` |
| `MODEL_DIR` | API | Where the `.pkl` models live (default `models/saved`) |
| `HF_MODEL_REPO` | API | Optional: pull models from the Hub when not on disk |
| `REACT_APP_API_URL` | Vercel | Where the dashboard sends requests |

### Getting the models to the container

`models/saved/` is gitignored, so a container built from this repository has no
models and every ticker returns "no signal". Train first:

```bash
python main.py train     # writes models/saved/*_xgb.json
du -sh models/saved
```

Then pick whichever fits:

- **Under ~100MB:** drop `models/saved/` from `.gitignore` and commit them. At
  roughly 40KB per ticker this is the likely case, and it is the simplest
  thing that works — nothing to fetch, nothing to fail at startup. A
  serverless function has no writable cache, so this is required on Vercel.
- **Larger:** push them to a Hugging Face model repo and set `HF_MODEL_REPO`.
  The API downloads each model on first use and caches it, on disk and then in
  memory.

Only the repository named in `HF_MODEL_REPO` is ever read. Unpickling executes
code, so the source has to be one you chose.

## 🗺️ Roadmap

| Phase | Description | Status |
|-------|-------------|--------|
| 1 | Data Pipeline & Cloud Infra | ✅ Complete |
| 2 | ML Model Development | ✅ Complete |
| 3 | Sentiment Engine & News Crawler | ✅ Complete |
| 4 | Signal Engine & Trade Logic | ✅ Complete |
| 5 | DevOps, Containers & CI/CD | 🔄 In Progress |
| 6 | Dashboard, API & Product Launch | ⏳ Upcoming |

---

## 🛠️ Tech Stack

### Cloud & DevOps
- **AWS** — EC2, S3, Lambda, EKS, CloudWatch
- **Docker & Kubernetes** — containerisation & orchestration
- **Terraform** — infrastructure as code
- **GitHub Actions** — CI/CD pipeline

### Backend & Data
- **Python 3.12** — core language
- **FastAPI** — REST API backend
- **MongoDB** — stock data storage
- **Pandas** — data processing

### AI & ML
- **LSTM** — price prediction
- **XGBoost** — signal classification
- **FinBERT** — financial sentiment NLP

### Frontend
- **React** — interactive dashboard
- **Recharts** — data visualisation

---

## 📁 Project Structure
quantsense/
├── pipeline/
│   ├── fetch.py        # pull stock data from APIs
│   ├── clean.py        # clean & add indicators
│   └── store.py        # save to MongoDB
├── data/
│   └── raw/            # local CSV storage
├── logs/               # pipeline logs
├── config.py           # stock list & settings
├── logger.py           # logging setup
├── main.py             # pipeline entry point
└── requirements.txt

---

## 🚀 Getting Started

```bash
# clone the repo
git clone https://github.com/MayankSinghMewari/QuantSense.git
cd QuantSense

# install dependencies
pip install -r requirements.txt

# set up environment
cp .env.example .env
# add your credentials to .env

# run the pipeline
python main.py
```

---

## 📊 Stocks Covered

100 Indian stocks across sectors including Banking, IT, Energy, Pharma, Defence, FMCG, Auto, Fintech and more — covering Nifty 50, Midcap and Smallcap segments.

---

## 👨‍💻 Author

**Mayank Singh Mewari**  
Cloud & DevOps Engineer | AI Enthusiast  
[![GitHub](https://img.shields.io/badge/GitHub-MayankSinghMewari-black?style=flat&logo=github)](https://github.com/MayankSinghMewari)

---

<div align="center">
⭐ Star this repo if you find it useful!
</div>

--- 

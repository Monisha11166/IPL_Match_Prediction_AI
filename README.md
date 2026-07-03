# 🏏 CricketGPT — IPL Match Prediction
### Powered by IBM Watsonx.ai · Granite Foundation Models

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-green?logo=flask)](https://flask.palletsprojects.com)
[![IBM Watsonx](https://img.shields.io/badge/IBM-Watsonx.ai-0062ff?logo=ibm)](https://www.ibm.com/watsonx)

A full-stack AI-powered IPL match prediction web application with an interactive
chat interface, win probability visualization, team dashboards, and tournament
standings — all driven by IBM's Granite large language model.

---

## 📋 Table of Contents

- [Features](#-features)
- [Project Structure](#-project-structure)
- [Quick Start (Local)](#-quick-start-local)
- [IBM Watsonx.ai Setup](#-ibm-watsonxai-setup)
- [Customising the AI Agent](#-customising-the-ai-agent)
- [API Reference](#-api-reference)
- [Deployment](#-deployment)
- [Demo Mode](#-demo-mode)
- [Tech Stack](#-tech-stack)

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔮 **Match Predictor** | Select two IPL teams, choose a venue, and get an AI-powered full match analysis |
| 📊 **Win Probability** | Animated probability bars showing each team's chance of winning |
| 💬 **AI Chat** | Conversational IPL analyst; ask anything about teams, players, venues |
| 🏆 **Standings** | IPL 2024 points table with playoff zone highlighting and form badges |
| 👥 **Team Cards** | Click any team to view stats and launch AI analysis |
| 🌙 **Dark/Light Mode** | Persisted theme preference with smooth transitions |
| 📱 **Mobile Responsive** | Fully responsive layout with offcanvas navigation |
| 🤖 **Agent Instructions** | One-section customization of AI behavior, prediction logic, safety rules |

---

## 📁 Project Structure

```
IPL_Match_prediction/
├── app.py                  ← Flask app + Watsonx.ai + AGENT_INSTRUCTIONS
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── .env                    ← Your secrets (create from .env.example — never commit)
│
├── templates/
│   └── index.html          ← Main HTML template (Jinja2)
│
└── static/
    ├── css/
    │   └── style.css       ← Dark/light theme styles + animations
    └── js/
        └── app.js          ← Frontend logic (predictions, chat, team modal)
```

---

## 🚀 Quick Start (Local)

### Prerequisites
- Python 3.10 or higher
- pip
- An IBM Cloud account (free tier works for demo)

### Step 1 — Clone / download the project

```bash
cd IPL_Match_prediction
```

### Step 2 — Create a virtual environment

```bash
# Windows (PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# macOS / Linux
python -m venv venv
source venv/bin/activate
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Configure environment variables

```bash
# Copy the example and fill in your credentials
copy .env.example .env      # Windows
cp  .env.example .env       # macOS/Linux
```

Then edit `.env`:

```env
IBM_API_KEY=1LwhF09dTdC-X-ow9djvpEjoZtkIdgpQOJzMqzHlN2-8
WATSONX_PROJECT_ID=1b5544cc-976a-48d2-b364-ecf6584c5936
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_MODEL_ID=ibm/granite-3-8b-instruct
FLASK_SECRET_KEY=change-me-in-production
```

### Step 5 — Run the application

```bash
python app.py
```

Open your browser at **http://localhost:5000** 🎉

---

## 🔑 IBM Watsonx.ai Setup

### 1. Create an IBM Cloud account
Visit [https://cloud.ibm.com/registration](https://cloud.ibm.com/registration) (free tier available)

### 2. Get your API Key
1. Log in to IBM Cloud → **Manage → Access (IAM)**
2. Click **API Keys → Create** → give it a name → copy the key
3. Paste into `.env` as `IBM_API_KEY`

### 3. Create a Watsonx.ai Project
1. Go to [https://dataplatform.cloud.ibm.com](https://dataplatform.cloud.ibm.com)
2. Click **New Project → Create an empty project**
3. Note the **Project ID** from the URL (36-character UUID)
4. Paste into `.env` as `WATSONX_PROJECT_ID`

### 4. Choose a Region
| Region | URL |
|---|---|
| US Dallas | `https://us-south.ml.cloud.ibm.com` |
| EU Frankfurt | `https://eu-de.ml.cloud.ibm.com` |
| UK London | `https://eu-gb.ml.cloud.ibm.com` |

### 5. Supported Granite Models
| Model ID | Best For |
|---|---|
| `ibm/granite-3-8b-instruct` | Balanced quality & speed ✅ recommended |
| `ibm/granite-13b-instruct-v2` | Deeper analysis |
| `ibm/granite-20b-multilingual` | Multi-language support |

---

## 🤖 Customising the AI Agent

The `AGENT_INSTRUCTIONS` constant at the top of [`app.py`](app.py) controls everything
about how the AI behaves. You can edit it without touching any other code.

### Sections you can customise:

```python
AGENT_INSTRUCTIONS = """
=== ROLE & PERSONA ===        ← Change the AI's name, expertise, tone, language

=== PREDICTION LOGIC ===      ← Adjust factor weights (form, H2H, venue, players…)

=== ANALYSIS STYLE ===        ← Control response structure, length, formatting

=== RESPONSE FORMAT ===       ← Markdown headings and section order

=== SAFETY RULES ===          ← Banned topics, disclaimers, redirection policy

=== IPL-SPECIFIC PREFERENCES ===  ← Team details, venue info, analytics focus

=== SPECIAL QUERY TYPES ===   ← Map query patterns to response templates
"""
```

**Example — Change win probability format:**
```python
# Find this line in AGENT_INSTRUCTIONS:
Format win probability explicitly as: "WIN_PROBABILITY: TeamA=XX%, TeamB=YY%"
# Change to whatever tag you prefer — just update parse_win_probability() to match
```

**Example — Change tone from professional to casual:**
```python
# In === ROLE & PERSONA ===
- Tone : Casual, fun, use cricket slang (dukkar, tonk, corridor of uncertainty…)
```

---

## 📡 API Reference

All endpoints return JSON.

### `GET /api/status`
Health check and Watsonx.ai connection status.
```json
{
  "status": "running",
  "watsonx_connected": true,
  "model": "ibm/granite-3-8b-instruct",
  "timestamp": "2024-05-01T10:00:00Z",
  "version": "2.0.0"
}
```

### `POST /api/predict`
Generate a full match prediction.
```json
// Request
{ "team1": "CSK", "team2": "MI", "venue": "Wankhede Stadium", "query": "" }

// Response
{
  "analysis":    "<markdown string>",
  "team1":       "CSK",
  "team2":       "MI",
  "team1_name":  "Chennai Super Kings",
  "team2_name":  "Mumbai Indians",
  "team1_prob":  58,
  "team2_prob":  42,
  "winner":      "CSK",
  "winner_name": "Chennai Super Kings",
  "demo_mode":   false
}
```

### `POST /api/chat`
Conversational IPL query.
```json
// Request
{ "message": "Who is the best bowler in IPL 2024?" }

// Response
{ "response": "<markdown string>", "demo_mode": false }
```

### `GET /api/teams`
All 10 IPL teams with metadata.

### `GET /api/standings`
2024 IPL points table (enriched with team name and colour).

### `GET /api/team/<TEAM_CODE>`
Detailed stats for a single team (e.g. `/api/team/CSK`).

### `POST /api/clear-chat`
Clear session chat history.

---

## 🌐 Deployment

### Option A — Gunicorn (Linux/Mac Production)

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

### Option B — Docker

Create a `Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
```

```bash
docker build -t cricketgpt .
docker run -p 5000:5000 --env-file .env cricketgpt
```

### Option C — IBM Code Engine (Serverless)

```bash
# Install IBM Cloud CLI
ibmcloud login
ibmcloud ce project create --name cricketgpt
ibmcloud ce app create \
  --name cricketgpt \
  --image icr.io/your-registry/cricketgpt:latest \
  --env-from-secret cricketgpt-secrets \
  --port 5000
```

### Option D — Railway / Render / Heroku

Set environment variables in the platform's dashboard, then deploy:
```bash
# Procfile (create this file)
web: gunicorn app:app
```

---

## 🎭 Demo Mode

If you haven't configured IBM Watsonx.ai credentials yet, the app runs in
**Demo Mode** automatically:

- All prediction routes work with realistic randomly-generated responses
- The chat assistant handles common IPL queries (standings, top batsmen, venue info)
- A yellow "Demo Mode" badge is shown on predictions
- The status pill shows "Demo Mode" instead of "Watsonx Connected"

Demo mode is perfect for UI testing and development without API credits.

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| **AI / LLM** | IBM Watsonx.ai · Granite 3 8B Instruct |
| **Backend** | Python 3.11 · Flask 3.0 · Flask-CORS |
| **Frontend** | Bootstrap 5.3 · Vanilla JS ES6+ · marked.js |
| **Icons** | Bootstrap Icons 1.11 |
| **Fonts** | Inter · JetBrains Mono (Google Fonts) |
| **Deployment** | Gunicorn · Docker · IBM Code Engine |

---

## 📝 Licence

MIT — free to use, modify, and distribute.

---

<div align="center">
  Made with ❤️ using <strong>IBM Watsonx.ai</strong> · Granite Models
</div>
